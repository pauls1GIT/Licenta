"""Shared helpers used by multiple learning-plan interactors.

These are pure functions and a single service class (``LessonProvider``).
Nothing here knows about HTTP, FastAPI, or any infrastructure detail.
"""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from app.domain.domain_constants import ALLOWED_LANGUAGES
from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import ValidationError

if TYPE_CHECKING:
    from app.application.interfaces.external_service_gateways import LessonGenerator
    from app.application.interfaces.unit_of_work_interface import UnitOfWork


# ---------------------------------------------------------------------------
# Language validation
# ---------------------------------------------------------------------------

def ensure_language(language: str) -> str:
    """Normalise and validate a target language string."""
    lang = language.strip().lower()
    if lang not in ALLOWED_LANGUAGES:
        raise ValidationError(
            "Invalid language",
            {"language": language, "allowed": sorted(ALLOWED_LANGUAGES)},
        )
    return lang


# ---------------------------------------------------------------------------
# Criterion-progress helpers (pure — operate on already-fetched data)
# ---------------------------------------------------------------------------

def all_cp_passed(all_cp: list, mod: ModuleDefinition) -> bool:
    """Return True when every criterion in *mod* appears as passed in *all_cp*."""
    passed_ids = {r.criterion_id for r in all_cp if r.passed}
    return all(c.id in passed_ids for c in mod.criteria)


# ---------------------------------------------------------------------------
# Telemetry helpers (require an open UoW session)
# ---------------------------------------------------------------------------

def get_session_history(uow: "UnitOfWork", attempt_id: str) -> list[dict]:
    """Return past EXERCISE_ANSWER events for *attempt_id* as plain dicts."""
    events = uow.learning_plan.get_telemetry_events(attempt_id, event_type="EXERCISE_ANSWER")
    history: list[dict] = []
    for e in events:
        try:
            payload = json.loads(e.payload_json or "{}")
            history.append(
                {
                    "criterion_id": e.criterion_id,
                    "prompt": payload.get("exercise_prompt"),
                    "user_answer": payload.get("user_answer"),
                    "is_correct": bool(e.is_correct),
                }
            )
        except (json.JSONDecodeError, TypeError):
            continue
    return history


def all_cp_passed_for_attempt(
    uow: "UnitOfWork", attempt_id: str, mod: ModuleDefinition
) -> bool:
    """Return True when every criterion threshold was met inside a single attempt."""
    events = uow.learning_plan.get_telemetry_events(attempt_id, event_type="EXERCISE_ANSWER")
    correct_counts: dict[str, int] = {}
    for e in events:
        if e.is_correct and e.criterion_id:
            correct_counts[e.criterion_id] = correct_counts.get(e.criterion_id, 0) + 1
    return all(
        correct_counts.get(c.id, 0) >= c.min_correct_exercises for c in mod.criteria
    )


def count_correct_for_criterion(
    uow: "UnitOfWork", attempt_id: str, criterion_id: str
) -> int:
    """Count correct EXERCISE_ANSWER events for *criterion_id* in *attempt_id*."""
    events = uow.learning_plan.get_telemetry_events(
        attempt_id, event_type="EXERCISE_ANSWER", criterion_id=criterion_id
    )
    return sum(1 for e in events if e.is_correct)


# ---------------------------------------------------------------------------
# Lesson provider service
# ---------------------------------------------------------------------------

class LessonProvider:
    """Fetches (or lazily generates) lesson content for a criterion.

    Opens its own UoW contexts so callers need not be inside an open session.
    """

    def __init__(self, uow: "UnitOfWork", lesson_generator: "LessonGenerator") -> None:
        self._uow = uow
        self._lesson_generator = lesson_generator

    def get_or_create(
        self,
        mod: ModuleDefinition,
        rendered: ModuleDefinition,
        criterion_id: str,
        language: str,
    ) -> str:
        """Return persisted lesson content, generating it via LLM on first access."""
        with self._uow:
            row = self._uow.module_lessons.get(mod.id, criterion_id, language)
            if row is not None:
                return str(row.content)

        # Not found — generate outside any open DB session
        criterion = next((c for c in rendered.criteria if c.id == criterion_id), None)
        if not criterion:
            return ""

        content = self._lesson_generator.generate_lesson(
            module_title=rendered.title,
            subject=rendered.subject,
            language=language,
            criterion_id=criterion_id,
            criterion_description=criterion.description,
        )

        with self._uow:
            self._uow.module_lessons.save(mod.id, criterion_id, language, content)
            self._uow.commit()

        return content

