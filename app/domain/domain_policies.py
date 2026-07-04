from __future__ import annotations

from typing import TYPE_CHECKING

from .domain_constants import ALLOWED_LANGUAGES, DIFFICULTIES, LESSON_CATEGORIES, TOPICS, XP_RULES
from .domain_errors import ValidationError

if TYPE_CHECKING:
    from .domain_entities import CriterionProgress, ModuleDefinition


def normalize_text(value: str | None) -> str:
    return " ".join((value or "").strip().lower().split())


def normalize_answer_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return ", ".join(str(x) for x in value)
    return "" if value is None else str(value)


def ensure_language(language: str) -> str:
    value = language.strip().lower()
    if value not in ALLOWED_LANGUAGES:
        raise ValidationError("Invalid language", {"language": language})
    return value


def ensure_topic(topic: str) -> str:
    value = topic.strip().lower()
    if value not in TOPICS:
        raise ValidationError("Invalid topic", {"topic": topic})
    return value


def ensure_difficulty(difficulty: str) -> str:
    value = difficulty.strip().lower()
    if value not in DIFFICULTIES:
        raise ValidationError("Invalid difficulty", {"difficulty": difficulty})
    return value


def ensure_lesson_category(category: str) -> str:
    value = category.strip().upper()
    if value not in LESSON_CATEGORIES:
        raise ValidationError("Invalid category", {"category": category})
    return value


def streak_multiplier(streak: int) -> float:
    if streak >= 14:
        return 1.50
    if streak >= 7:
        return 1.25
    if streak >= 3:
        return 1.10
    return 1.00


def xp_for(source_type: str) -> int:
    return int(XP_RULES.get(source_type, 0))


def level_from_xp(total: int) -> dict:
    level = 1
    threshold = 100
    remaining = int(total)
    while remaining >= threshold:
        remaining -= threshold
        level += 1
        threshold += 50
    return {"level": level, "xp_into_level": remaining, "xp_for_next_level": threshold}


def difficulty_from_mastery(mastery: float) -> str:
    if mastery >= 0.80:
        return "hard"
    if mastery >= 0.60:
        return "medium"
    return "easy"


# ---------------------------------------------------------------------------
# Learning Plan policies
# ---------------------------------------------------------------------------

def all_criteria_passed(
    criteria_progress: list[CriterionProgress],
    module_def: ModuleDefinition,
) -> bool:
    """Return True only when every criterion in the module definition has been passed."""
    passed_ids = {cp.criterion_id for cp in criteria_progress if cp.passed}
    return all(c.id in passed_ids for c in module_def.criteria)


def prerequisites_completed(
    module_def: ModuleDefinition,
    completed_module_ids: set[str],
) -> bool:
    """Return True when all declared prerequisites are present in completed_module_ids."""
    return all(prereq in completed_module_ids for prereq in module_def.prerequisites)

