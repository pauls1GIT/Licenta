"""Use case: explicitly mark a module as complete when all criteria are passed."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import AttemptAlreadyCompletedError, NotFoundError, ValidationError
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import all_cp_passed
from app.application.contracts.learning_plan_contracts import CompleteModuleOutput


class CompleteModule:
    """Explicitly complete a module — only allowed when all criteria have been passed."""

    def __init__(self, uow: UnitOfWork, module_registry: Dict[str, ModuleDefinition]) -> None:
        self._uow = uow
        self._registry = module_registry

    def execute(self, user_id: int, attempt_id: str) -> CompleteModuleOutput:
        with self._uow:
            attempt = self._uow.learning_plan.get_attempt(attempt_id, user_id)
            if not attempt:
                raise NotFoundError("Module attempt")
            if attempt.status == "COMPLETED":
                raise AttemptAlreadyCompletedError()

            mod = self._get_module_or_404(attempt.module_id)
            all_cp = self._uow.learning_plan.get_criterion_progress(
                user_id, attempt.module_id, attempt.language
            )
            if not all_cp_passed(all_cp, mod):
                unpassed = [
                    c.id for c in mod.criteria
                    if not any(r.criterion_id == c.id and r.passed for r in all_cp)
                ]
                raise ValidationError(
                    "Cannot complete module: some criteria have not been passed",
                    {"unpassed_criteria": unpassed},
                )

            attempt = self._uow.learning_plan.complete_attempt(attempt)
            self._uow.commit()
            attempt_module_id = attempt.module_id
            attempt_language = attempt.language
            attempt_completed_at = attempt.completed_at

        return CompleteModuleOutput(
            attempt_id=attempt_id,
            module_id=attempt_module_id,
            language=attempt_language,
            status="COMPLETED",
            completed_at=attempt_completed_at.isoformat() if attempt_completed_at else None,
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

