"""AI call logger — application-layer service.

Follows clean architecture: this class holds no SQLAlchemy imports.
It delegates persistence to an ``AICallLogRepository`` obtained via the
UnitOfWork, and separately appends a JSONL entry to a log file for
quick grep-ability.

The UoW factory is injected at construction time (composition root).
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_DEFAULT_LOG_FILE = Path(__file__).resolve().parents[3] / "logs" / "ai_calls.jsonl"


class AICallLogger:
    """Records every LLM chat-completion call to the DB (via UoW/repo) and a JSONL file.

    Usage inside an AI adapter::

        with self._ai_logger.record("OpenAILanguageTutor.challenge", self.model, messages) as rec:
            response = self.client.chat.completions.create(...)
            rec.set_response(response)
    """

    def __init__(self, uow_factory: Callable, log_file: Path = _DEFAULT_LOG_FILE) -> None:
        """
        Args:
            uow_factory: A zero-argument callable that returns a fresh UnitOfWork
                         (e.g. ``lambda: SqlAlchemyUnitOfWork(SessionLocal)``).
            log_file:    Path to the append-only JSONL file.
        """
        self._uow_factory = uow_factory
        self._log_file = log_file
        self._log_file.parent.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def record(self, caller: str, model: str, messages: list[dict]) -> "_CallRecord":
        """Return a context-manager that times the call and saves on exit."""
        return _CallRecord(caller, model, messages, self)

    # ------------------------------------------------------------------
    # Internal persistence helpers — called by _CallRecord only
    # ------------------------------------------------------------------

    def _persist(self, entry: dict) -> None:
        self._write_db(entry)
        self._write_file(entry)

    def _write_db(self, entry: dict) -> None:
        try:
            uow = self._uow_factory()
            with uow:
                uow.ai_call_logs.save(
                    caller=entry["caller"],
                    model=entry["model"],
                    messages_json=json.dumps(entry["messages"], ensure_ascii=False),
                    response_text=entry.get("response_text"),
                    prompt_tokens=entry.get("prompt_tokens"),
                    completion_tokens=entry.get("completion_tokens"),
                    total_tokens=entry.get("total_tokens"),
                    duration_ms=entry.get("duration_ms"),
                    error=entry.get("error"),
                )
                uow.commit()
        except Exception as exc:  # logging must never crash the main flow
            logger.warning("AICallLogger: DB write failed — %s", exc)

    def _write_file(self, entry: dict) -> None:
        try:
            line = json.dumps(entry, ensure_ascii=False, default=str)
            with open(self._log_file, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception as exc:
            logger.warning("AICallLogger: file write failed — %s", exc)


class _CallRecord:
    """Context manager returned by :meth:`AICallLogger.record`."""

    def __init__(self, caller: str, model: str, messages: list[dict], owner: AICallLogger) -> None:
        self._caller = caller
        self._model = model
        self._messages = messages
        self._owner = owner
        self._start: float = 0.0
        self._response: Any = None
        self._error: str | None = None

    def __enter__(self) -> "_CallRecord":
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        duration_ms = int((time.perf_counter() - self._start) * 1000)
        if exc_val is not None:
            self._error = f"{type(exc_val).__name__}: {exc_val}"

        entry: dict = {
            "id": str(uuid.uuid4()),
            "caller": self._caller,
            "model": self._model,
            "messages": self._messages,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "duration_ms": duration_ms,
            "error": self._error,
        }

        if self._response is not None:
            try:
                entry["response_text"] = self._response.choices[0].message.content or ""
            except Exception:
                pass
            try:
                usage = self._response.usage
                if usage:
                    entry["prompt_tokens"] = usage.prompt_tokens
                    entry["completion_tokens"] = usage.completion_tokens
                    entry["total_tokens"] = usage.total_tokens
            except Exception:
                pass

        self._owner._persist(entry)
        return False  # never suppress exceptions

    def set_response(self, response: Any) -> None:
        """Register the successful API response so its content/usage are logged."""
        self._response = response

