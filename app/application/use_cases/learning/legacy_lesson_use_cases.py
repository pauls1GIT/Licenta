"""Use cases for legacy one-shot 10-question lessons."""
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
    GetLegacyLessonOutput,
    LessonLanguageProgress,
    LessonProgressOutput,
    LessonQuestionResult,
    StartLegacyLessonOutput,
    SubmitLegacyLessonOutput,
)


class LegacyLessonUseCases:
    """Interactors for the legacy one-shot lesson flow (all 10 answers submitted at once)."""

    def __init__(self, uow: UnitOfWork, tutor: LanguageTutor, grader: AnswerGrader, event_bus: EventBus) -> None:
        self._uow = uow
        self._tutor = tutor
        self._grader = grader
        self._event_bus = event_bus

    def progress(self, user_id: int, languages: list[str]) -> LessonProgressOutput:
        """Return the next lesson order per language for a user."""
        with self._uow:
            return LessonProgressOutput(
                languages=[
                    LessonLanguageProgress(
                        language=lang,
                        next_lesson_order=self._uow.lessons.get_next_lesson_order(user_id, lang),
                    )
                    for lang in sorted(languages)
                ]
            )

    def start(
        self,
        user_id: int,
        language: str,
        category: str,
        scenario: str | None,
        difficulty: str,
    ) -> StartLegacyLessonOutput:
        """Generate a new legacy lesson and persist it."""
        language = ensure_language(language)
        category = ensure_lesson_category(category)
        difficulty = (difficulty or "medium").lower()

        with self._uow:
            if difficulty == "adaptive":
                topic = "grammar" if category == "GENERAL_NOTIONS" else (scenario or "scenario")
                difficulty = self._uow.mastery.adaptive_difficulty(user_id, language, topic)
            else:
                difficulty = ensure_difficulty(difficulty)

            topic_focus = self._uow.lessons.choose_theme(user_id, language, category, scenario)
            payload = self._tutor.learn_generate(language, category, scenario, difficulty, topic_focus)
            row = self._uow.lessons.create_legacy_session(
                user_id, language, category, scenario, payload, difficulty, topic_focus
            )
            self._uow.lessons.record_theme(user_id, language, category, scenario, topic_focus)
            self._uow.commit()

            data = json.loads(payload)
            for question in data.get("questions", []):
                question.pop("answer", None)
            return StartLegacyLessonOutput(
                lesson_id=row.id,
                lesson_order=row.lesson_order,
                difficulty=difficulty,
                lesson=data,
            )

    def submit(self, user_id: int, lesson_id: str, answers: list) -> SubmitLegacyLessonOutput:
        """Grade all submitted answers, update mastery, and award XP if passed."""
        if not answers:
            raise ValidationError("answers required")

        with self._uow:
            lesson = self._uow.lessons.get_legacy_session(lesson_id)
            if not lesson or lesson.user_id != user_id:
                raise NotFoundError("lesson")

            payload = json.loads(lesson.payload)
            questions = payload.get("questions", [])
            if len(questions) != 10:
                raise AppError("INVALID_LESSON_PAYLOAD", "invalid lesson payload", 500)

            ans_map = {answer.q_index: answer.answer for answer in answers}
            correct = 0
            results: list[LessonQuestionResult] = []
            lesson_topic = lesson.topic_focus or (
                "grammar" if lesson.category == "GENERAL_NOTIONS" else (lesson.scenario or "scenario")
            )

            for index, question in enumerate(questions):
                expected = question.get("answer")
                qtype = (question.get("type") or "").upper()
                if qtype == "TRUE_FALSE" and isinstance(expected, bool):
                    expected = "true" if expected else "false"
                got_text = normalize_answer_value(ans_map.get(index))
                ok = self._grader.check(got_text, str(expected), qtype)
                if ok:
                    correct += 1
                else:
                    self._uow.review.create_item(
                        user_id, lesson.language, lesson_topic,
                        "LEARN", lesson.id, question.get("question", ""), str(expected),
                    )
                results.append(LessonQuestionResult(q_index=index, correct=ok, explanation=question.get("explanation", "")))

            self._uow.mastery.record_result(user_id, lesson.language, lesson_topic, correct / 10.0)
            self._uow.lessons.bump_legacy_attempt(lesson)

            passed = correct >= 7
            xp_awarded = 0
            if passed and not lesson.xp_awarded:
                first_try = lesson.attempts == 1
                xp_awarded = self._event_bus.publish(
                    LessonPassedEvent(
                        user_id=user_id,
                        lesson_id=lesson.id,
                        language=lesson.language,
                        category=lesson.category,
                        difficulty=lesson.difficulty,
                        score=correct,
                        total=10,
                        first_try=first_try,
                        scenario=lesson.scenario or None,
                        duration_seconds=lesson.duration_seconds or 0,
                    )
                )
                self._uow.lessons.mark_legacy_passed(lesson)
                self._uow.lessons.mark_legacy_xp_awarded(lesson)
                self._uow.lessons.mark_completed(
                    user_id,
                    lesson.language,
                    lesson.lesson_order or self._uow.lessons.get_next_lesson_order(user_id, lesson.language),
                    lesson.id,
                )

            self._uow.commit()
            return SubmitLegacyLessonOutput(
                lesson_id=lesson.id,
                score=correct,
                passed=passed,
                min_required=7,
                attempts=lesson.attempts,
                xp_awarded=xp_awarded,
                difficulty=lesson.difficulty,
                lesson_order=lesson.lesson_order,
                results=results,
            )

    def get(self, user_id: int, lesson_id: str) -> GetLegacyLessonOutput:
        """Return a legacy lesson (without answers)."""
        with self._uow:
            lesson = self._uow.lessons.get_legacy_session(lesson_id)
            if not lesson or lesson.user_id != user_id:
                raise NotFoundError("lesson")
            data = json.loads(lesson.payload)
            for question in data.get("questions", []):
                question.pop("answer", None)
            return GetLegacyLessonOutput(
                lesson_id=lesson.id,
                language=lesson.language,
                category=lesson.category,
                scenario=lesson.scenario,
                difficulty=lesson.difficulty,
                lesson_order=lesson.lesson_order,
                attempts=lesson.attempts,
                passed=lesson.passed,
                lesson=data,
            )
