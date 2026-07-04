"""Use case: start a LEARN or REVISION attempt on a module."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import (
    ModuleNotCompletedError,
    NotFoundError,
    PrerequisiteNotMetError,
    ValidationError,
)
from app.domain.domain_policies import prerequisites_completed
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import ensure_language
from app.application.contracts.learning_plan_contracts import ModuleAttemptStartOutput


class StartModuleAttempt:
    """Create a new attempt for a module in LEARN or REVISION mode."""

    def __init__(self, uow: UnitOfWork, module_registry: Dict[str, ModuleDefinition]) -> None:
        self._uow = uow
        self._registry = module_registry

    def execute(
        self,
        user_id: int,
        module_id: str,
        language: str,
        mode: str = "LEARN",
    ) -> ModuleAttemptStartOutput:
        lang = ensure_language(language)
        mode = mode.upper()
        if mode not in {"LEARN", "REVISION"}:
            raise ValidationError("mode must be 'LEARN' or 'REVISION'")

        mod = self._get_module_or_404(module_id)

        with self._uow:
            completed_ids = self._uow.learning_plan.get_completed_module_ids(user_id, lang)

            if mode == "REVISION":
                if module_id not in completed_ids:
                    raise ModuleNotCompletedError(module_id)
            else:
                if not prerequisites_completed(mod, completed_ids):
                    raise PrerequisiteNotMetError(module_id)

            attempt = self._uow.learning_plan.create_attempt(
                user_id=user_id,
                module_id=module_id,
                module_version=mod.schema_version,
                language=lang,
                mode=mode,
            )
            self._uow.commit()
            attempt_id_val = attempt.id
            attempt_status_val = attempt.status
            attempt_started_at_val = attempt.started_at

        return ModuleAttemptStartOutput(
            attempt_id=attempt_id_val,
            module_id=module_id,
            module_version=mod.schema_version,
            language=lang,
            mode=mode,
            status=attempt_status_val,
            started_at=attempt_started_at_val.isoformat(),
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

