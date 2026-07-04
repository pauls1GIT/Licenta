"""Learning Use Cases — thin facade over legacy and step lesson interactors.

All real logic lives in the ``learning/`` sub-package:
- ``LegacyLessonUseCases`` — one-shot 10-question lessons (legacy flow)
- ``StepLessonUseCases``   — question-by-question step lessons (current flow)
"""
from __future__ import annotations

from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.external_service_gateways import AnswerGrader, LanguageTutor
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning import LegacyLessonUseCases, StepLessonUseCases
from app.application.contracts.learning_contracts import (
    GetLegacyLessonOutput,
    LessonProgressOutput,
    StartLegacyLessonOutput,
    StepAnswerOutput,
    StepAttemptOutput,
    SubmitLegacyLessonOutput,
)


class LearningUseCases:
    """Facade — delegates to LegacyLessonUseCases and StepLessonUseCases.

    The presentation layer (controller + composition root) requires no changes.
    """

    def __init__(self, uow: UnitOfWork, tutor: LanguageTutor, grader: AnswerGrader, event_bus: EventBus) -> None:
        self._legacy = LegacyLessonUseCases(uow, tutor, grader, event_bus)
        self._step = StepLessonUseCases(uow, tutor, grader, event_bus)

    # ------------------------------------------------------------------
    # Shared
    # ------------------------------------------------------------------

    def progress(self, user_id: int, languages: list[str]) -> LessonProgressOutput:
        return self._legacy.progress(user_id, languages)

    # ------------------------------------------------------------------
    # Legacy lesson flow
    # ------------------------------------------------------------------

    def start_legacy_lesson(self, user_id: int, language: str, category: str, scenario: str | None, difficulty: str) -> StartLegacyLessonOutput:
        return self._legacy.start(user_id, language, category, scenario, difficulty)

    def submit_legacy_lesson(self, user_id: int, lesson_id: str, answers: list) -> SubmitLegacyLessonOutput:
        return self._legacy.submit(user_id, lesson_id, answers)

    def get_legacy_lesson(self, user_id: int, lesson_id: str) -> GetLegacyLessonOutput:
        return self._legacy.get(user_id, lesson_id)

    # ------------------------------------------------------------------
    # Step lesson flow
    # ------------------------------------------------------------------

    def start_step_lesson(self, user_id: int, language: str, category: str, scenario: str | None, difficulty: str | None) -> StepAttemptOutput:
        return self._step.start(user_id, language, category, scenario, difficulty)

    def answer_step_lesson(self, user_id: int, attempt_id: str, question_index: int, answer) -> StepAnswerOutput:
        return self._step.answer(user_id, attempt_id, question_index, answer)

    def retry_step_lesson(self, user_id: int, attempt_id: str) -> StepAttemptOutput:
        return self._step.retry(user_id, attempt_id)

    def get_step_attempt(self, user_id: int, attempt_id: str) -> StepAttemptOutput:
        return self._step.get_attempt(user_id, attempt_id)
