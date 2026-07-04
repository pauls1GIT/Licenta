"""Learning interactors sub-package.

Two groups:
- ``LegacyLessonUseCases``  — one-shot 10-question lessons (legacy API)
- ``StepLessonUseCases``    — question-by-question step lessons (current API)

The ``LearningUseCases`` facade in the parent module delegates to both so the
presentation layer requires no changes.
"""
from app.application.use_cases.learning.legacy_lesson_use_cases import LegacyLessonUseCases
from app.application.use_cases.learning.step_lesson_use_cases import StepLessonUseCases

__all__ = ["LegacyLessonUseCases", "StepLessonUseCases"]

