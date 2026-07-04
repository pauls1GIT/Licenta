"""Use case: retrieve the learning-plan DAG with per-user progress."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_policies import prerequisites_completed
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import ensure_language
from app.application.contracts.learning_plan_contracts import (
    CriterionPlanStatus,
    LearningPlanOutput,
    ModuleNodeOutput,
)


class GetLearningPlan:
    """Return all modules with per-user status for a target language."""

    def __init__(self, uow: UnitOfWork, module_registry: Dict[str, ModuleDefinition]) -> None:
        self._uow = uow
        self._registry = module_registry

    def execute(self, user_id: int, language: str) -> LearningPlanOutput:
        lang = ensure_language(language)
        all_modules = self._registry

        with self._uow:
            completed_ids = self._uow.learning_plan.get_completed_module_ids(user_id, lang)
            in_progress_ids: set[str] = set()
            active_attempt_ids: dict[str, str] = {}
            for mid in all_modules:
                attempt = self._uow.learning_plan.get_active_attempt(user_id, mid, lang)
                if attempt and attempt.status == "IN_PROGRESS":
                    in_progress_ids.add(mid)
                    active_attempt_ids[mid] = attempt.id
            criterion_progress_map: dict[str, list] = {
                mid: self._uow.learning_plan.get_criterion_progress(user_id, mid, lang)
                for mid in all_modules
            }

        nodes: list[ModuleNodeOutput] = []
        for mid, mod in all_modules.items():
            rendered = mod.render(lang)
            status = self._module_status(mid, completed_ids, in_progress_ids)
            cp_rows = criterion_progress_map[mid]
            cp_by_id = {row.criterion_id: row for row in cp_rows}
            criteria_out = [
                CriterionPlanStatus(
                    id=c.id,
                    description=c.description,
                    weight=c.weight,
                    passed=bool(cp_by_id[c.id].passed) if c.id in cp_by_id else False,
                    attempts=int(cp_by_id[c.id].attempts) if c.id in cp_by_id else 0,
                )
                for c in rendered.criteria
            ]
            nodes.append(
                ModuleNodeOutput(
                    id=mid,
                    title=rendered.title,
                    subject=rendered.subject,
                    level=rendered.level,
                    language=lang,
                    schema_version=rendered.schema_version,
                    prerequisites=rendered.prerequisites,
                    status=status,
                    criteria=criteria_out,
                    active_attempt_id=active_attempt_ids.get(mid),
                )
            )

        return LearningPlanOutput(language=lang, modules=nodes)

    # ------------------------------------------------------------------
    def _module_status(
        self,
        module_id: str,
        completed_ids: set[str],
        in_progress_ids: set[str],
    ) -> str:
        if module_id in completed_ids:
            return "COMPLETED"
        mod = self._registry[module_id]
        if not prerequisites_completed(mod, completed_ids):
            return "LOCKED"
        if module_id in in_progress_ids:
            return "IN_PROGRESS"
        return "AVAILABLE"

