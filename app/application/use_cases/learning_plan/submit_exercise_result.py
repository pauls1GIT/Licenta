"""Use case: evaluate a submitted exercise answer, update progress, award XP.

XP is awarded indirectly: the use case publishes domain events
(CriterionPassedEvent, ModuleCompletedEvent, ModuleRevisionCompletedEvent)
and a registered XpAwardingHandler reacts to them.  This keeps the XP policy
out of the exercise-evaluation logic and makes each concern independently
replaceable or testable.
"""
from __future__ import annotations

import json
from typing import Dict

from anyio import notify_closing

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import AttemptAlreadyCompletedError, NotFoundError, ValidationError
from app.domain.domain_events import (
    CriterionPassedEvent,
    ModuleCompletedEvent,
    ModuleRevisionCompletedEvent,
)
from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.external_service_gateways import LearningPlanTutor
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.learning_plan_contracts import ExerciseResultOutput
from app.application.use_cases.learning_plan.shared import (
    all_cp_passed,
    all_cp_passed_for_attempt,
    count_correct_for_criterion,
    get_session_history,
)


class SubmitExerciseResult:
    """Evaluate a submitted answer and advance module/criterion progress.

    XP is awarded by publishing domain events to the injected EventBus rather
    than calling the XP repository directly.  The bus dispatches to the
    XpAwardingHandler (wired at the composition root), which shares the same
    UnitOfWork transaction.
    """

    def __init__(
        self,
        uow: UnitOfWork,
        module_registry: Dict[str, ModuleDefinition],
        tutor: LearningPlanTutor,
        event_bus: EventBus,
    ) -> None:
        self._uow = uow
        self._registry = module_registry
        self._tutor = tutor
        self._event_bus = event_bus

    def execute(
        self,
        user_id: int,
        attempt_id: str,
        criterion_id: str,
        user_answer: str,
        response_time_ms: int | None = None,
    ) -> ExerciseResultOutput:
        with self._uow:
            attempt = self._uow.learning_plan.get_attempt(attempt_id, user_id)
            if not attempt:
                raise NotFoundError("Module attempt")
            if attempt.status == "COMPLETED":
                raise AttemptAlreadyCompletedError()

            mod = self._get_module_or_404(attempt.module_id)
            rendered = mod.render(attempt.language)

            criterion = next((c for c in rendered.criteria if c.id == criterion_id), None)
            if not criterion:
                raise ValidationError(
                    f"Criterion '{criterion_id}' does not belong to module '{attempt.module_id}'"
                )

            # Retrieve the most recent EXERCISE_GENERATED event for grading context
            gen_events = self._uow.learning_plan.get_telemetry_events(
                attempt_id, event_type="EXERCISE_GENERATED", criterion_id=criterion_id
            )
            last_gen = gen_events[0] if gen_events else None
            exercise_data: dict = {}
            if last_gen:
                try:
                    exercise_data = json.loads(last_gen.payload_json or "{}")
                except json.JSONDecodeError:
                    pass

            q_type = str(exercise_data.get("type", "FREE_TEXT")).upper()
            correct_answer = str(exercise_data.get("correct_answer", "")).strip()
            prompt = str(exercise_data.get("prompt", criterion.description))

            app_passed = False
            feedback = ""
            correct_example = None

            # ---- Auto-grading (MCQ / TRUE_FALSE) ----
            if q_type in {"MCQ", "TRUE_FALSE"}:
                if user_answer.strip().lower() == correct_answer.lower():
                    app_passed = True
                    feedback = "Correct!"
                else:
                    feedback = f"The correct answer was: {correct_answer}"
                    correct_example = correct_answer
            else:
                # LLM evaluation (FREE_TEXT, TRANSLATE, FILL_BLANK)
                session_history = get_session_history(self._uow, attempt_id)
                lesson_row = self._uow.module_lessons.get(
                    attempt.module_id, criterion_id, attempt.language
                )
                lesson_content: str | None = str(lesson_row.content) if lesson_row else None
                evaluation = self._tutor.evaluate_answer(
                    criterion_id=criterion_id,
                    criterion_description=criterion.description,
                    exercise=prompt,
                    user_answer=user_answer,
                    session_history=session_history,
                    lesson_content=lesson_content,
                )
                app_passed = bool(evaluation.get("passed", False))
                feedback = str(evaluation.get("feedback", ""))
                correct_example = evaluation.get("correct_example")

            # Log telemetry
            self._uow.learning_plan.log_telemetry(
                attempt_id=attempt_id,
                criterion_id=criterion_id,
                event_type="EXERCISE_ANSWER",
                is_correct=app_passed,
                response_time_ms=response_time_ms,
                payload={
                    "user_answer": user_answer,
                    "exercise_prompt": prompt,
                    "exercise_type": q_type,
                    "correct_answer": correct_answer,
                    "app_decision": app_passed,
                },
            )

            # Check criterion threshold
            criterion_passed = False
            if app_passed:
                correct_so_far = count_correct_for_criterion(self._uow, attempt_id, criterion_id)
                criterion_passed = correct_so_far >= criterion.min_correct_exercises

            # Augment feedback with remaining exercises needed
            if app_passed and not criterion_passed:
                correct_so_far = count_correct_for_criterion(self._uow, attempt_id, criterion_id)
                remaining = criterion.min_correct_exercises - correct_so_far
                if remaining > 0:
                    feedback = (
                        f"{feedback} Keep going — {remaining} more correct exercise(s) needed "
                        f"to fully master this skill."
                    )

            # Check if criterion was already passed globally (before this submission)
            all_cp_before = self._uow.learning_plan.get_criterion_progress(
                user_id, attempt.module_id, attempt.language
            )
            already_passed_globally = any(
                r.criterion_id == criterion_id and r.passed for r in all_cp_before
            )

            # Upsert criterion progress
            cp = self._uow.learning_plan.upsert_criterion_progress(
                user_id=user_id,
                module_id=attempt.module_id,
                criterion_id=criterion_id,
                passed=criterion_passed,
                language=attempt.language,
            )

            xp_awarded = 0

            # Emit event for first-time criterion pass — XpAwardingHandler reacts
            if criterion_passed and not already_passed_globally:
                xp_awarded += self._event_bus.publish(
                    CriterionPassedEvent(
                        user_id=user_id,
                        module_id=attempt.module_id,
                        criterion_id=criterion_id,
                        language=attempt.language,
                        mode=attempt.mode,
                        attempt_id=attempt_id,
                    )
                )

            # Check module completion
            module_complete = False
            if attempt.mode == "REVISION":
                module_complete = all_cp_passed_for_attempt(self._uow, attempt_id, mod)
            else:
                all_cp = self._uow.learning_plan.get_criterion_progress(
                    user_id, attempt.module_id, attempt.language
                )
                module_complete = all_cp_passed(all_cp, mod)

            if module_complete and attempt.status != "COMPLETED":
                attempt = self._uow.learning_plan.complete_attempt(attempt)

                if attempt.mode == "LEARN":
                    all_cp = self._uow.learning_plan.get_criterion_progress(
                        user_id, attempt.module_id, attempt.language
                    )
                    all_first_try = all(int(r.attempts) == 1 for r in all_cp if r.passed)
                    # Emit event — XpAwardingHandler awards MODULE_COMPLETED XP + bonus
                    xp_awarded += self._event_bus.publish(
                        ModuleCompletedEvent(
                            user_id=user_id,
                            module_id=attempt.module_id,
                            language=attempt.language,
                            attempt_id=attempt.id,
                            all_first_try=all_first_try,
                        )
                    )
                else:
                    # Emit event — XpAwardingHandler awards MODULE_REVISION_COMPLETED XP
                    xp_awarded += self._event_bus.publish(
                        ModuleRevisionCompletedEvent(
                            user_id=user_id,
                            module_id=attempt.module_id,
                            language=attempt.language,
                            attempt_id=attempt.id,
                        )
                    )

            self._uow.commit()
            cp_attempts_val = int(cp.attempts)
            correct_count_val = count_correct_for_criterion(self._uow, attempt_id, criterion_id)

        return ExerciseResultOutput(
            attempt_id=attempt_id,
            criterion_id=criterion_id,
            correct=app_passed,
            passed=criterion_passed,
            feedback=feedback,
            correct_example=correct_example,
            criterion_attempts=cp_attempts_val,
            correct_count=correct_count_val,
            required=criterion.min_correct_exercises,
            module_completed=module_complete,
            xp_awarded=xp_awarded,
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

