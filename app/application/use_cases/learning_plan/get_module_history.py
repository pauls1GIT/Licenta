"""Use case: full learning history for a user+module+language triple."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import NotFoundError
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import ensure_language
from app.application.contracts.learning_plan_contracts import (
    AttemptStats,
    CriterionProgressRecord,
    ModuleHistoryOutput,
)


class GetModuleHistory:
    """Return all past attempts with per-attempt stats and lifetime criterion progress."""

    def __init__(self, uow: UnitOfWork, module_registry: Dict[str, ModuleDefinition]) -> None:
        self._uow = uow
        self._registry = module_registry

    def execute(self, user_id: int, module_id: str, language: str) -> ModuleHistoryOutput:
        lang = ensure_language(language)
        mod = self._get_module_or_404(module_id)
        rendered = mod.render(lang)

        with self._uow:
            attempts_raw = self._uow.learning_plan.get_attempts_for_module(user_id, module_id, lang)
            cp_rows = self._uow.learning_plan.get_criterion_progress(user_id, module_id, lang)
            cp_by_id = {r.criterion_id: r for r in cp_rows}

            # Collect per-attempt stats before building frozen dataclasses
            attempts_data: list[AttemptStats] = []
            lifetime_correct: dict[str, int] = {}

            for a in attempts_raw:
                events = self._uow.learning_plan.get_telemetry_events(a.id, event_type="EXERCISE_ANSWER")
                exercises_total = len(events)
                exercises_correct = sum(1 for e in events if e.is_correct)

                crit_counts: dict[str, int] = {}
                for e in events:
                    if e.is_correct and e.criterion_id:
                        crit_counts[e.criterion_id] = crit_counts.get(e.criterion_id, 0) + 1
                        lifetime_correct[e.criterion_id] = lifetime_correct.get(e.criterion_id, 0) + 1

                passed_cids = {c.id for c in rendered.criteria if crit_counts.get(c.id, 0) >= c.min_correct_exercises}

                attempts_data.append(AttemptStats(
                    attempt_id=a.id,
                    mode=a.mode,
                    status=a.status,
                    started_at=a.started_at.isoformat() if a.started_at else None,
                    completed_at=a.completed_at.isoformat() if a.completed_at else None,
                    duration_seconds=(
                        int((a.completed_at - a.started_at).total_seconds())
                        if a.completed_at and a.started_at else None
                    ),
                    exercises_total=exercises_total,
                    exercises_correct=exercises_correct,
                    criteria_passed_in_attempt=len(passed_cids),
                    criteria_total=len(rendered.criteria),
                ))

        criterion_progress_out: list[CriterionProgressRecord] = [
            CriterionProgressRecord(
                id=c.id,
                description=c.description,
                weight=c.weight,
                required=c.min_correct_exercises,
                passed=bool(cp_by_id[c.id].passed) if c.id in cp_by_id else False,
                attempts=int(cp_by_id[c.id].attempts) if c.id in cp_by_id else 0,
                lifetime_correct=lifetime_correct.get(c.id, 0),
                first_passed_at=(
                    cp_by_id[c.id].first_passed_at.isoformat()
                    if c.id in cp_by_id and cp_by_id[c.id].first_passed_at else None
                ),
                last_attempted_at=(
                    cp_by_id[c.id].last_attempted_at.isoformat()
                    if c.id in cp_by_id and cp_by_id[c.id].last_attempted_at else None
                ),
            )
            for c in rendered.criteria
        ]

        return ModuleHistoryOutput(
            module_id=module_id,
            module_title=rendered.title,
            language=lang,
            total_attempts=len(attempts_data),
            attempts=attempts_data,
            criterion_progress=criterion_progress_out,
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

