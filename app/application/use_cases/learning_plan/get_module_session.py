"""Use case: return the current session state and a freshly generated exercise."""
from __future__ import annotations

import json
from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import AttemptAlreadyCompletedError, NotFoundError, ValidationError
from app.application.interfaces.external_service_gateways import LearningPlanTutor, LessonGenerator
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import (
    LessonProvider,
    get_session_history,
)
from app.application.contracts.learning_plan_contracts import (
    CriterionSessionStatus,
    ModuleSessionOutput,
)


class GetModuleSession:
    """Return the current session state and a freshly generated exercise.

    Args:
        target_criterion_id: When provided the LLM is constrained to generate
            an exercise for that specific criterion only.
    """

    def __init__(
        self,
        uow: UnitOfWork,
        module_registry: Dict[str, ModuleDefinition],
        tutor: LearningPlanTutor,
        lesson_generator: LessonGenerator,
    ) -> None:
        self._uow = uow
        self._registry = module_registry
        self._tutor = tutor
        self._lesson_provider = LessonProvider(uow, lesson_generator)

    def execute(
        self,
        user_id: int,
        attempt_id: str,
        target_criterion_id: str | None = None,
    ) -> ModuleSessionOutput:
        with self._uow:
            attempt = self._uow.learning_plan.get_attempt(attempt_id, user_id)
            if not attempt:
                raise NotFoundError("Module attempt")
            if attempt.status == "COMPLETED":
                raise AttemptAlreadyCompletedError()
            cp_rows = self._uow.learning_plan.get_criterion_progress(
                user_id, attempt.module_id, attempt.language
            )
            attempt_id_val = attempt.id
            attempt_module_id = attempt.module_id
            attempt_language = attempt.language
            attempt_mode = attempt.mode
            attempt_status = attempt.status
            cp_rows_data = [
                {"criterion_id": r.criterion_id, "passed": bool(r.passed), "attempts": int(r.attempts)}
                for r in cp_rows
            ]

        mod = self._get_module_or_404(attempt_module_id)
        rendered = mod.render(attempt_language)

        session_history = get_session_history(self._uow, attempt_id_val)

        # Correct counts per criterion for this attempt
        correct_counts_session: dict[str, int] = {}
        for h in session_history:
            if h["is_correct"] and h["criterion_id"]:
                cid = h["criterion_id"]
                correct_counts_session[cid] = correct_counts_session.get(cid, 0) + 1

        min_required: dict[str, int] = {c.id: c.min_correct_exercises for c in rendered.criteria}

        passed_this_session = {
            cid for cid, cnt in correct_counts_session.items()
            if cnt >= min_required.get(cid, 1)
        }

        progress_summary: dict[str, dict] = {}
        for r in cp_rows_data:
            cid = r["criterion_id"]
            is_passed = r["passed"]
            if attempt_mode == "REVISION":
                is_passed = cid in passed_this_session
            progress_summary[cid] = {
                "passed": is_passed,
                "attempts": r["attempts"],
                "correct_count": correct_counts_session.get(cid, 0),
                "required": min_required.get(cid, 1),
            }

        # Validate and apply target criterion override
        if target_criterion_id:
            valid_ids = {c.id for c in rendered.criteria}
            if target_criterion_id not in valid_ids:
                raise ValidationError(
                    f"Criterion '{target_criterion_id}' does not belong to module '{attempt_module_id}'"
                )
            effective_criterion_ids = [target_criterion_id]
            if target_criterion_id in progress_summary:
                progress_summary[target_criterion_id] = {
                    **progress_summary[target_criterion_id],
                    "passed": False,
                }
        else:
            effective_criterion_ids = [c.id for c in rendered.criteria]

        # Enrich LLM context with lesson material (lazy-generate if absent)
        lessons_text = ""
        for c in rendered.criteria:
            lesson_content = self._lesson_provider.get_or_create(
                mod, rendered, c.id, attempt_language
            )
            if lesson_content:
                lessons_text += (
                    f"\n\n--- LESSON: {c.description} ---\n"
                    f"{lesson_content}\n"
                    f"--- END LESSON ---"
                )

        enriched_llm_context = rendered.llm_context
        if lessons_text:
            enriched_llm_context = (
                rendered.llm_context
                + "\n\nSTUDENT LESSON MATERIAL (assume the student has read and understood all of the following):"
                + lessons_text
            )

        exercise_json = self._tutor.generate_exercise(
            llm_context=enriched_llm_context,
            revision_prompt=rendered.revision_prompt if attempt_mode == "REVISION" else None,
            progress_summary=progress_summary,
            mode=attempt_mode,
            criterion_ids=effective_criterion_ids,
            session_history=session_history,
        )

        cp_by_id = {r["criterion_id"]: r for r in cp_rows_data}
        criteria_status: list[CriterionSessionStatus] = []
        for c in rendered.criteria:
            passed = cp_by_id[c.id]["passed"] if c.id in cp_by_id else False
            if attempt_mode == "REVISION":
                passed = c.id in passed_this_session
            criteria_status.append(
                CriterionSessionStatus(
                    id=c.id,
                    description=c.description,
                    weight=c.weight,
                    passed=passed,
                    attempts=cp_by_id[c.id]["attempts"] if c.id in cp_by_id else 0,
                    correct_count=correct_counts_session.get(c.id, 0),
                    required=c.min_correct_exercises,
                )
            )

        try:
            exercise = json.loads(exercise_json)
        except (json.JSONDecodeError, TypeError):
            exercise = {"raw": exercise_json}

        # Ensure returned criterion_id is valid
        valid_criterion_ids = {c.id for c in rendered.criteria}
        if isinstance(exercise, dict) and exercise.get("criterion_id") not in valid_criterion_ids:
            if target_criterion_id:
                exercise["criterion_id"] = target_criterion_id
            else:
                unpassed = [
                    c.id for c in rendered.criteria
                    if not progress_summary.get(c.id, {}).get("passed")
                ]
                exercise["criterion_id"] = unpassed[0] if unpassed else rendered.criteria[0].id

        # Persist the generated exercise (with correct_answer) in telemetry
        with self._uow:
            self._uow.learning_plan.log_telemetry(
                attempt_id=attempt_id_val,
                criterion_id=exercise.get("criterion_id"),
                event_type="EXERCISE_GENERATED",
                is_correct=None,
                response_time_ms=None,
                payload=exercise,
            )
            self._uow.commit()

        # Strip correct_answer before returning to UI
        if isinstance(exercise, dict):
            exercise.pop("correct_answer", None)

        return ModuleSessionOutput(
            attempt_id=attempt_id_val,
            module_id=attempt_module_id,
            module_title=rendered.title,
            language=attempt_language,
            mode=attempt_mode,
            status=attempt_status,
            criteria=criteria_status,
            exercise=exercise,
            targeted_criterion_id=target_criterion_id,
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

