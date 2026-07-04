"""Use cases for step-by-step (question-by-question) lessons."""
from __future__ import annotations

import json

from app.domain.domain_errors import AppError, NotFoundError, ValidationError
from app.domain.domain_events import LessonPassedEvent
from app.domain.domain_policies import (
    ensure_difficulty,
    ensure_language,
    ensure_lesson_category,
    normalize_answer_value,
)
from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.external_service_gateways import AnswerGrader, LanguageTutor
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.learning_contracts import (
    LessonAnswerRecord,
    LessonContent,
    ProgressInfo,
    StepAnswerOutput,
    StepAttemptOutput,
)


def _build_step_attempt(raw: dict, answers: list | None = None) -> StepAttemptOutput:
    """Convert the dict returned by LessonRepository.serialize_attempt to a typed output."""
    lesson_data = raw.get("lesson", {})
    lesson = LessonContent(
        language=lesson_data.get("language", ""),
        category=lesson_data.get("category", ""),
        scenario=lesson_data.get("scenario"),
        theme=lesson_data.get("theme"),
        difficulty=lesson_data.get("difficulty", ""),
        text_target=lesson_data.get("text_target"),
        translation_en=lesson_data.get("translation_en"),
        explanations=lesson_data.get("explanations", []),
    )
    return StepAttemptOutput(
        attempt_id=raw["attempt_id"],
        template_id=raw["template_id"],
        status=raw["status"],
        current_index=raw["current_index"],
        correct_count=raw["correct_count"],
        total_questions=raw["total_questions"],
        attempt_number=raw["attempt_number"],
        passed=raw["passed"],
        xp_awarded=raw["xp_awarded"],
        lesson=lesson,
        next_question=raw.get("next_question"),
        answers=answers,
    )


class StepLessonUseCases:
    """Interactors for the step lesson flow (one question answered at a time)."""

    def __init__(self, uow: UnitOfWork, tutor: LanguageTutor, grader: AnswerGrader, event_bus: EventBus) -> None:
        self._uow = uow
        self._tutor = tutor
        self._grader = grader
        self._event_bus = event_bus

    def start(
        self,
        user_id: int,
        language: str,
        category: str,
        scenario: str | None,
        difficulty: str | None,
    ) -> StepAttemptOutput:
        """Generate a lesson template, create a new attempt, and return the first question."""
        language = ensure_language(language)
        category = ensure_lesson_category(category)
        scenario = scenario.strip().lower() if scenario else None
        if category == "REAL_SCENARIOS" and not scenario:
            raise ValidationError("Scenario required")
        difficulty = (difficulty or "adaptive").lower()

        with self._uow:
            topic_for_adapt = "grammar" if category == "GENERAL_NOTIONS" else (scenario or "scenario")
            if difficulty == "adaptive":
                difficulty = self._uow.mastery.adaptive_difficulty(user_id, language, topic_for_adapt)
            else:
                difficulty = ensure_difficulty(difficulty)

            theme = self._uow.lessons.choose_theme(user_id, language, category, scenario)
            payload = self._tutor.learn_generate(language, category, scenario, difficulty, theme)
            data = json.loads(payload)
            if len(data.get("questions", [])) != 10:
                raise AppError(
                    "INVALID_GENERATED_LESSON",
                    "Generated lesson must contain exactly 10 questions",
                    500,
                )

            template = self._uow.lessons.create_template_from_payload(
                language, category, scenario, difficulty, theme, payload
            )
            attempt = self._uow.lessons.create_attempt(user_id, template.id)
            self._uow.lessons.record_theme(user_id, language, category, scenario, theme)
            self._uow.commit()
            raw = self._uow.lessons.serialize_attempt(attempt, include_first_question=True)
            if not raw:
                raise NotFoundError("lesson attempt")
            return _build_step_attempt(raw)

    def answer(self, user_id: int, attempt_id: str, question_index: int, answer) -> StepAnswerOutput:
        """Submit an answer to the current question and advance the attempt."""
        with self._uow:
            attempt = self._uow.lessons.get_attempt(attempt_id, user_id)
            if not attempt:
                raise NotFoundError("lesson attempt")
            if attempt.status in {"PASSED", "FAILED", "ABANDONED"}:
                raise ValidationError("lesson attempt already finished; retry it to answer again")
            if question_index != attempt.current_index:
                raise ValidationError(f"Expected question index {attempt.current_index}")

            template = self._uow.lessons.get_template(attempt.lesson_template_id)
            if not template:
                raise NotFoundError("lesson template")

            questions = json.loads(template.questions_json)
            if question_index < 0 or question_index >= len(questions):
                raise ValidationError("invalid question index")
            if self._uow.lessons.get_answer(attempt.id, question_index):
                raise ValidationError("question already answered")

            question = questions[question_index]
            qtype = (question.get("type") or "FREE_TEXT").upper()
            expected = question.get("answer")
            if qtype == "TRUE_FALSE":
                expected_text = "true" if expected is True else "false" if expected is False else str(expected)
            else:
                expected_text = str(expected)

            got_text = normalize_answer_value(answer)
            ok = self._grader.check(got_text, expected_text, qtype)
            answer_row = self._uow.lessons.save_answer(
                attempt, question_index, question, got_text, expected_text, ok
            )

            topic = template.theme or (
                "grammar" if template.category == "GENERAL_NOTIONS" else (template.scenario or "scenario")
            )
            if not ok:
                self._uow.review.create_item(
                    user_id, template.language, topic,
                    "LESSON_ATTEMPT", attempt.id, question.get("question", ""), expected_text,
                )

            completed = attempt.current_index >= len(questions)
            next_question = None
            xp_awarded = 0

            if completed:
                attempt = self._uow.lessons.finalize_attempt(attempt)
                self._uow.mastery.record_result(
                    user_id, template.language, topic,
                    attempt.correct_count / max(1, len(questions)),
                )
                if attempt.passed and not attempt.xp_awarded:
                    xp_awarded = self._event_bus.publish(
                        LessonPassedEvent(
                            user_id=user_id,
                            lesson_id=attempt.id,
                            language=template.language,
                            category=template.category,
                            difficulty=template.difficulty,
                            score=attempt.correct_count,
                            total=len(questions),
                            first_try=attempt.attempt_number == 1,
                            scenario=template.scenario or None,
                            theme=template.theme or None,
                        )
                    )
                    self._uow.lessons.mark_attempt_xp_awarded(attempt.id, xp_awarded)
                    order = self._uow.lessons.get_next_lesson_order(user_id, template.language)
                    self._uow.lessons.mark_completed(user_id, template.language, order, attempt.id)
            else:
                next_question = dict(questions[attempt.current_index])
                next_question.pop("answer", None)
                next_question["q_index"] = attempt.current_index

            self._uow.commit()
            return StepAnswerOutput(
                attempt_id=attempt.id,
                question_index=question_index,
                correct=ok,
                feedback=answer_row.feedback or "",
                correct_answer=expected_text,
                progress=ProgressInfo(
                    current=min(attempt.current_index + 1, len(questions)),
                    total=len(questions),
                ),
                next_question=next_question,
                completed=completed,
                score=attempt.correct_count,
                passed=attempt.passed,
                min_required=7,
                xp_awarded=xp_awarded,
                status=attempt.status,
                attempt_number=attempt.attempt_number,
            )

    def retry(self, user_id: int, attempt_id: str) -> StepAttemptOutput:
        """Reset a failed attempt so the student can try again."""
        with self._uow:
            attempt = self._uow.lessons.get_attempt(attempt_id, user_id)
            if not attempt:
                raise NotFoundError("lesson attempt")
            if attempt.passed:
                raise ValidationError("passed lessons cannot be retried for XP")
            attempt = self._uow.lessons.reset_attempt(attempt)
            self._uow.commit()
            raw = self._uow.lessons.serialize_attempt(attempt, include_first_question=True)
            if not raw:
                raise NotFoundError("lesson attempt")
            return _build_step_attempt(raw)

    def get_attempt(self, user_id: int, attempt_id: str) -> StepAttemptOutput:
        """Return the current state of an attempt including all answers so far."""
        with self._uow:
            attempt = self._uow.lessons.get_attempt(attempt_id, user_id)
            if not attempt:
                raise NotFoundError("lesson attempt")
            raw = self._uow.lessons.serialize_attempt(attempt, include_first_question=True)
            if not raw:
                raise NotFoundError("lesson attempt")
            answers = [
                LessonAnswerRecord(
                    q_index=row.question_index,
                    answer=row.user_answer,
                    correct=row.is_correct,
                    feedback=row.feedback,
                )
                for row in self._uow.lessons.answers_for_attempt(attempt.id)
            ]
            return _build_step_attempt(raw, answers=answers)
