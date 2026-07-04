"""Output contracts for the Learning Plan bounded context (DAG-based modules)."""
from __future__ import annotations

from dataclasses import dataclass


# -- Shared sub-objects --------------------------------------------------------

@dataclass(frozen=True)
class CriterionPlanStatus:
    """Criterion summary used in the learning-plan overview (get_plan)."""
    id: str
    description: str
    weight: float
    passed: bool
    attempts: int


@dataclass(frozen=True)
class CriterionSessionStatus:
    """Richer criterion status used inside an active module session."""
    id: str
    description: str
    weight: float
    passed: bool
    attempts: int
    correct_count: int
    required: int


@dataclass(frozen=True)
class AttemptStats:
    """Per-attempt statistics used in module history."""
    attempt_id: str
    mode: str
    status: str
    started_at: str | None
    completed_at: str | None
    duration_seconds: int | None
    exercises_total: int
    exercises_correct: int
    criteria_passed_in_attempt: int
    criteria_total: int


@dataclass(frozen=True)
class CriterionProgressRecord:
    """Lifetime per-criterion progress record used in module history."""
    id: str
    description: str
    weight: float
    required: int
    passed: bool
    attempts: int
    lifetime_correct: int
    first_passed_at: str | None
    last_attempted_at: str | None


# -- Top-level output contracts ------------------------------------------------

@dataclass(frozen=True)
class ModuleNodeOutput:
    id: str
    title: str
    subject: str
    level: str
    language: str
    schema_version: int
    prerequisites: list
    status: str          # LOCKED | AVAILABLE | IN_PROGRESS | COMPLETED
    criteria: list       # list[CriterionPlanStatus]
    active_attempt_id: str | None


@dataclass(frozen=True)
class LearningPlanOutput:
    language: str
    modules: list  # list[ModuleNodeOutput]


@dataclass(frozen=True)
class CriterionLessonOutput:
    module_id: str
    module_title: str
    language: str
    criterion_id: str
    description: str
    content: str  # Markdown lesson text


@dataclass(frozen=True)
class ModuleAttemptStartOutput:
    attempt_id: str
    module_id: str
    module_version: int
    language: str
    mode: str    # LEARN | REVISION
    status: str
    started_at: str  # ISO datetime string


@dataclass(frozen=True)
class ModuleSessionOutput:
    attempt_id: str
    module_id: str
    module_title: str
    language: str
    mode: str
    status: str
    criteria: list  # list[CriterionSessionStatus]
    exercise: dict  # raw exercise content (correct_answer stripped)
    targeted_criterion_id: str | None


@dataclass(frozen=True)
class ExerciseResultOutput:
    attempt_id: str
    criterion_id: str
    correct: bool
    passed: bool
    feedback: str
    correct_example: str | None
    criterion_attempts: int
    correct_count: int
    required: int
    module_completed: bool
    xp_awarded: int


@dataclass(frozen=True)
class CompleteModuleOutput:
    attempt_id: str
    module_id: str
    language: str
    status: str
    completed_at: str | None  # ISO datetime string


@dataclass(frozen=True)
class ModuleHistoryOutput:
    module_id: str
    module_title: str
    language: str
    total_attempts: int
    attempts: list       # list[AttemptStats]
    criterion_progress: list  # list[CriterionProgressRecord]


@dataclass(frozen=True)
class CriterionHistoryOutput:
    module_id: str
    module_title: str
    language: str
    criterion_id: str
    description: str
    required: int
    passed: bool
    total_attempts: int
    lifetime_correct: int
    lifetime_total: int
    accuracy_pct: float
    first_passed_at: str | None
    last_attempted_at: str | None
    exercises: list  # list[dict] — raw telemetry rows

