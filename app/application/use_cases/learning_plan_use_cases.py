"""Learning Plan Use Cases — thin facade over individual interactors."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.external_service_gateways import LearningPlanTutor, LessonGenerator
from app.application.interfaces.unit_of_work_interface import UnitOfWork

from app.application.use_cases.learning_plan import (
    CompleteModule,
    GetCriterionHistory,
    GetCriterionLesson,
    GetLearningPlan,
    GetModuleHistory,
    GetModuleSession,
    StartModuleAttempt,
    SubmitExerciseResult,
)
from app.application.contracts.learning_plan_contracts import (
    CompleteModuleOutput,
    CriterionHistoryOutput,
    CriterionLessonOutput,
    ExerciseResultOutput,
    LearningPlanOutput,
    ModuleAttemptStartOutput,
    ModuleHistoryOutput,
    ModuleSessionOutput,
)


class LearningPlanUseCases:
    """Facade — delegates every method to its dedicated interactor."""

    def __init__(
        self,
        uow: UnitOfWork,
        tutor: LearningPlanTutor,
        module_registry: Dict[str, ModuleDefinition],
        lesson_generator: LessonGenerator,
        event_bus: EventBus,
    ) -> None:
        self._get_plan = GetLearningPlan(uow, module_registry)
        self._get_criterion_lesson = GetCriterionLesson(uow, module_registry, lesson_generator)
        self._start_module_attempt = StartModuleAttempt(uow, module_registry)
        self._get_module_session = GetModuleSession(uow, module_registry, tutor, lesson_generator)
        self._submit_exercise_result = SubmitExerciseResult(uow, module_registry, tutor, event_bus)
        self._complete_module = CompleteModule(uow, module_registry)
        self._get_module_history = GetModuleHistory(uow, module_registry)
        self._get_criterion_history = GetCriterionHistory(uow, module_registry)

    def get_plan(self, user_id: int, language: str) -> LearningPlanOutput:
        return self._get_plan.execute(user_id, language)

    def get_criterion_lesson(self, module_id: str, criterion_id: str, language: str) -> CriterionLessonOutput:
        return self._get_criterion_lesson.execute(module_id, criterion_id, language)

    def start_module(self, user_id: int, module_id: str, language: str, mode: str = "LEARN") -> ModuleAttemptStartOutput:
        return self._start_module_attempt.execute(user_id, module_id, language, mode)

    def start_revision(self, user_id: int, module_id: str, language: str) -> ModuleAttemptStartOutput:
        return self._start_module_attempt.execute(user_id, module_id, language, mode="REVISION")

    def get_module_session(
        self,
        user_id: int,
        attempt_id: str,
        target_criterion_id: str | None = None,
    ) -> ModuleSessionOutput:
        return self._get_module_session.execute(user_id, attempt_id, target_criterion_id)

    def submit_exercise_result(
        self,
        user_id: int,
        attempt_id: str,
        criterion_id: str,
        user_answer: str,
        response_time_ms: int | None = None,
    ) -> ExerciseResultOutput:
        return self._submit_exercise_result.execute(
            user_id, attempt_id, criterion_id, user_answer, response_time_ms
        )

    def complete_module(self, user_id: int, attempt_id: str) -> CompleteModuleOutput:
        return self._complete_module.execute(user_id, attempt_id)

    def get_module_history(self, user_id: int, module_id: str, language: str) -> ModuleHistoryOutput:
        return self._get_module_history.execute(user_id, module_id, language)

    def get_criterion_history(
        self,
        user_id: int,
        module_id: str,
        criterion_id: str,
        language: str,
    ) -> CriterionHistoryOutput:
        return self._get_criterion_history.execute(user_id, module_id, criterion_id, language)
