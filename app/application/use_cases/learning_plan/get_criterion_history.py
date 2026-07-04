"""Use case: exercise-by-exercise history for a single criterion across all attempts."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import NotFoundError
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import ensure_language
from app.application.contracts.learning_plan_contracts import CriterionHistoryOutput


class GetCriterionHistory:
    """Return detailed exercise history for one criterion across all attempts."""

    def __init__(self, uow: UnitOfWork, module_registry: Dict[str, ModuleDefinition]) -> None:
        self._uow = uow
        self._registry = module_registry

    def execute(self, user_id: int, module_id: str, criterion_id: str, language: str) -> CriterionHistoryOutput:
        lang = ensure_language(language)
        mod = self._get_module_or_404(module_id)
        rendered = mod.render(lang)

        criterion = next((c for c in rendered.criteria if c.id == criterion_id), None)
        if not criterion:
            raise NotFoundError(f"Criterion '{criterion_id}' in module '{module_id}'")

        with self._uow:
            cp_rows = self._uow.learning_plan.get_criterion_progress(user_id, module_id, lang)
            cp = next((r for r in cp_rows if r.criterion_id == criterion_id), None)
            cp_data = {
                "passed": bool(cp.passed) if cp else False,
                "attempts": int(cp.attempts) if cp else 0,
                "first_passed_at": cp.first_passed_at.isoformat() if cp and cp.first_passed_at else None,
                "last_attempted_at": cp.last_attempted_at.isoformat() if cp and cp.last_attempted_at else None,
            }

            exercises = self._uow.learning_plan.get_all_telemetry_for_criterion(
                user_id, module_id, criterion_id, lang
            )

        total = len(exercises)
        correct = sum(1 for e in exercises if e["is_correct"])

        return CriterionHistoryOutput(
            module_id=module_id,
            module_title=rendered.title,
            language=lang,
            criterion_id=criterion_id,
            description=criterion.description,
            required=criterion.min_correct_exercises,
            passed=cp_data["passed"],
            total_attempts=cp_data["attempts"],
            lifetime_correct=correct,
            lifetime_total=total,
            accuracy_pct=round((correct / total * 100), 1) if total > 0 else 0.0,
            first_passed_at=cp_data["first_passed_at"],
            last_attempted_at=cp_data["last_attempted_at"],
            exercises=exercises,
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

