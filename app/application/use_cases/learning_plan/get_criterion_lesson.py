"""Use case: fetch (or lazily generate) a criterion lesson."""
from __future__ import annotations

from typing import Dict

from app.domain.domain_entities import ModuleDefinition
from app.domain.domain_errors import NotFoundError
from app.application.interfaces.external_service_gateways import LessonGenerator
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.use_cases.learning_plan.shared import LessonProvider, ensure_language
from app.application.contracts.learning_plan_contracts import CriterionLessonOutput


class GetCriterionLesson:
    """Return the lesson for a (module, criterion, language) triple.

    Lessons are NOT user-specific — generated once and cached in the DB.
    """

    def __init__(
        self,
        uow: UnitOfWork,
        module_registry: Dict[str, ModuleDefinition],
        lesson_generator: LessonGenerator,
    ) -> None:
        self._registry = module_registry
        self._lesson_provider = LessonProvider(uow, lesson_generator)

    def execute(self, module_id: str, criterion_id: str, language: str) -> CriterionLessonOutput:
        lang = ensure_language(language)
        mod = self._get_module_or_404(module_id)
        rendered = mod.render(lang)

        criterion = next((c for c in rendered.criteria if c.id == criterion_id), None)
        if not criterion:
            raise NotFoundError(f"Criterion '{criterion_id}' in module '{module_id}'")

        content = self._lesson_provider.get_or_create(mod, rendered, criterion_id, lang)

        return CriterionLessonOutput(
            module_id=module_id,
            module_title=rendered.title,
            language=lang,
            criterion_id=criterion_id,
            description=criterion.description,
            content=content,
        )

    def _get_module_or_404(self, module_id: str) -> ModuleDefinition:
        mod = self._registry.get(module_id)
        if not mod:
            raise NotFoundError(f"Module '{module_id}'")
        return mod

