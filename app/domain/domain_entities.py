from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List


@dataclass(frozen=True)
class User:
    id: int
    username: str
    password_hash: str


@dataclass
class UserStreak:
    user_id: int
    current_streak: int = 0
    last_activity_date: date | None = None
    freeze_tokens: int = 1
    used_freezes: int = 0
    recoveries_used: int = 0


@dataclass
class DailyGoal:
    user_id: int
    xp_goal: int = 50
    lessons_goal: int = 1


@dataclass
class ChallengeSession:
    id: str
    user_id: int
    language: str
    topic: str
    difficulty: str
    question_type: str
    prompt: str
    answer: str
    awarded: bool = False
    duration_seconds: int | None = None
    completed_at: datetime | None = None


@dataclass
class LessonAttemptState:
    id: str
    user_id: int
    status: str
    current_index: int
    correct_count: int
    total_questions: int
    attempt_number: int
    passed: bool = False
    xp_awarded: bool = False


@dataclass
class ReviewItem:
    id: str
    user_id: int
    language: str
    topic: str
    prompt: str
    answer: str
    next_review_at: datetime | None = None


@dataclass
class BattleLobby:
    id: str
    code: str
    host_id: int
    language: str
    topic: str
    difficulty: str
    num_questions: int
    max_players: int
    status: str


@dataclass
class BattleRoomState:
    lobby_id: str
    host_id: int
    language: str
    topic: str
    difficulty: str
    num_questions: int
    players: dict[int, object] = field(default_factory=dict)
    usernames: dict[int, str] = field(default_factory=dict)
    scores: dict[int, int] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Learning Plan (DAG-based structured learning)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CriterionDefinition:
    id: str
    description: str
    weight: float = 1.0
    min_correct_exercises: int = 1  # How many correct answers needed to pass this criterion


@dataclass(frozen=True)
class ModuleDefinition:
    """Pure value object loaded from a JSON module file.

    Text fields (llm_context, revision_prompt, criteria descriptions) are
    template strings and may contain ``{language}`` placeholders.  Call
    ``render(language)`` to get a fully-resolved copy before passing to
    the LLM or presenting to the user.
    """
    id: str
    schema_version: int
    level: str
    title: str
    subject: str
    prerequisites: List[str]
    llm_context: str        # may contain {language}
    revision_prompt: str    # may contain {language}
    criteria: List[CriterionDefinition]

    def render(self, language: str) -> "ModuleDefinition":
        """Return a new ModuleDefinition with all {language} placeholders filled in."""
        lang = language.capitalize()
        return ModuleDefinition(
            id=self.id,
            schema_version=self.schema_version,
            level=self.level,
            title=self.title,
            subject=self.subject,
            prerequisites=self.prerequisites,
            llm_context=self.llm_context.replace("{language}", lang),
            revision_prompt=self.revision_prompt.replace("{language}", lang),
            criteria=[
                CriterionDefinition(
                    id=c.id,
                    description=c.description.replace("{language}", lang),
                    weight=c.weight,
                    min_correct_exercises=c.min_correct_exercises,
                )
                for c in self.criteria
            ],
        )


@dataclass
class ModuleAttempt:
    id: str
    user_id: int
    module_id: str
    module_version: int
    language: str
    mode: str          # "LEARN" | "REVISION"
    status: str        # "IN_PROGRESS" | "COMPLETED" | "ABANDONED"
    started_at: datetime
    completed_at: datetime | None = None


@dataclass
class ModuleCriterionLesson:
    """Lazily generated, language-specific lesson for a single module criterion.

    Lessons are NOT user-specific — they are shared content keyed on
    (module_id, criterion_id, language).  Once generated they are persisted
    and reused for all students.
    """
    id: str
    module_id: str
    criterion_id: str
    language: str
    content: str            # Markdown lesson text
    generated_at: datetime


@dataclass
class CriterionProgress:
    id: str
    user_id: int
    module_id: str
    criterion_id: str
    passed: bool = False
    attempts: int = 0
    first_passed_at: datetime | None = None
    last_attempted_at: datetime | None = None

