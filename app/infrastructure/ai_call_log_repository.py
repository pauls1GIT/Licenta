"""SQLAlchemy implementation of the AICallLogRepository port."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.infrastructure.db import sqlalchemy_models as models


class SQLAlchemyAICallLogRepository:
    """Persists LLM call records.  Never commits — that is the UoW's responsibility."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(
        self,
        *,
        caller: str,
        model: str,
        messages_json: str,
        response_text: str | None,
        prompt_tokens: int | None,
        completion_tokens: int | None,
        total_tokens: int | None,
        duration_ms: int | None,
        error: str | None,
    ) -> None:
        row = models.AICallLog(
            id=str(uuid.uuid4()),
            caller=caller,
            model=model,
            messages_json=messages_json,
            response_text=response_text,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            duration_ms=duration_ms,
            error=error,
        )
        self.db.add(row)
        self.db.flush()

