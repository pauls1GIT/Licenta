"""SQLAlchemy implementation of the ModuleLessonRepository port."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.infrastructure.db import sqlalchemy_models as models


class SQLAlchemyModuleLessonRepository:
    """Persist and retrieve lazily generated per-criterion lessons.

    Lessons are NOT user-specific: they are shared content keyed on
    (module_id, criterion_id, language).
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, module_id: str, criterion_id: str, language: str):
        """Return the stored lesson row or None if not yet generated."""
        return (
            self.db.query(models.ModuleCriterionLesson)
            .filter(
                models.ModuleCriterionLesson.module_id == module_id,
                models.ModuleCriterionLesson.criterion_id == criterion_id,
                models.ModuleCriterionLesson.language == language.lower(),
            )
            .first()
        )

    def save(self, module_id: str, criterion_id: str, language: str, content: str):
        """Persist a newly generated lesson.  Caller is responsible for commit."""
        row = models.ModuleCriterionLesson(
            module_id=module_id,
            criterion_id=criterion_id,
            language=language.lower(),
            content=content,
        )
        self.db.add(row)
        self.db.flush()
        return row

