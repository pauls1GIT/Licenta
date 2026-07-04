from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# -- Input contracts ---------------------------------------------------------

@dataclass(frozen=True)
class StartLessonInput:
    user_id: int
    language: str
    category: str
    scenario: str | None = None
    difficulty: str | None = None

@dataclass(frozen=True)
class SubmitLegacyLessonInput:
    user_id: int
    lesson_id: str
    answers: list[Any]

@dataclass(frozen=True)
class SubmitLessonAnswerInput:
    user_id: int
    attempt_id: str
    question_index: int
    answer: Any

# -- Output contracts ---------------------------------------------------------

@dataclass(frozen=True)
class LessonLanguageProgress:
    language: str
    next_lesson_order: int


@dataclass(frozen=True)
class LessonProgressOutput:
    languages: list  # list[LessonLanguageProgress]


@dataclass(frozen=True)
class StartLegacyLessonOutput:
    lesson_id: str
    lesson_order: int | None
    difficulty: str
    lesson: dict  # parsed lesson JSON (answers stripped)


@dataclass(frozen=True)
class LessonQuestionResult:
    q_index: int
    correct: bool
    explanation: str


@dataclass(frozen=True)
class SubmitLegacyLessonOutput:
    lesson_id: str
    score: int
    passed: bool
    min_required: int
    attempts: int
    xp_awarded: int
    difficulty: str
    lesson_order: int | None
    results: list  # list[LessonQuestionResult]


@dataclass(frozen=True)
class GetLegacyLessonOutput:
    lesson_id: str
    language: str
    category: str
    scenario: str | None
    difficulty: str
    lesson_order: int | None
    attempts: int
    passed: bool
    lesson: dict  # parsed lesson JSON (answers stripped)


@dataclass(frozen=True)
class LessonContent:
    """Metadata about the lesson template (language, theme, etc.)."""
    language: str
    category: str
    scenario: str | None
    theme: str | None
    difficulty: str
    text_target: str | None
    translation_en: str | None
    explanations: list


@dataclass(frozen=True)
class LessonAnswerRecord:
    q_index: int
    answer: str
    correct: bool
    feedback: str | None


@dataclass(frozen=True)
class StepAttemptOutput:
    """Returned by start/retry step-lesson — one question at a time."""
    attempt_id: str
    template_id: str
    status: str
    current_index: int
    correct_count: int
    total_questions: int
    attempt_number: int
    passed: bool
    xp_awarded: int
    lesson: LessonContent
    next_question: dict | None
    answers: list | None = None  # populated only by get_attempt


@dataclass(frozen=True)
class ProgressInfo:
    current: int
    total: int


@dataclass(frozen=True)
class StepAnswerOutput:
    """Returned after submitting a single step-lesson answer."""
    attempt_id: str
    question_index: int
    correct: bool
    feedback: str
    correct_answer: str
    progress: ProgressInfo
    next_question: dict | None
    completed: bool
    score: int
    passed: bool
    min_required: int
    xp_awarded: int
    status: str
    attempt_number: int

