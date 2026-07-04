"""Learning Plan interactors package.

Each public class is a single-responsibility use-case interactor.
The legacy ``LearningPlanUseCases`` facade in the parent module delegates
to these classes so the presentation layer requires no changes.
"""
from app.application.use_cases.learning_plan.get_plan import GetLearningPlan
from app.application.use_cases.learning_plan.get_criterion_lesson import GetCriterionLesson
from app.application.use_cases.learning_plan.start_module_attempt import StartModuleAttempt
from app.application.use_cases.learning_plan.get_module_session import GetModuleSession
from app.application.use_cases.learning_plan.submit_exercise_result import SubmitExerciseResult
from app.application.use_cases.learning_plan.complete_module import CompleteModule
from app.application.use_cases.learning_plan.get_module_history import GetModuleHistory
from app.application.use_cases.learning_plan.get_criterion_history import GetCriterionHistory
from app.application.use_cases.learning_plan.xp_event_handlers import XpAwardingHandler

__all__ = [
    "GetLearningPlan",
    "GetCriterionLesson",
    "StartModuleAttempt",
    "GetModuleSession",
    "SubmitExerciseResult",
    "CompleteModule",
    "GetModuleHistory",
    "GetCriterionHistory",
    "XpAwardingHandler",
]

