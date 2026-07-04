"""Verbose request/response logging middleware.

Every HTTP request is:
  - logged to stdout with full details (method, path, query, status, timing).
  - persisted via the UnitOfWork / RequestLogRepository port so that no
    infrastructure detail leaks into the presentation layer.

Dependency flow (respects Uncle Bob's Dependency Rule):
  Presentation  →  Application (UnitOfWork port)
                       ↑
                 Infrastructure (SqlAlchemyUnitOfWork)   [injected at startup]
"""
from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.infrastructure.db.database_session import SessionLocal
from app.infrastructure.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork

logger = logging.getLogger("app.requests")

# Maximum bytes read from the request body for logging (never stores huge blobs).
_MAX_BODY_BYTES = 8_192


class VerboseRequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every HTTP request + response to the console and to the DB.

    The DB write goes through ``SqlAlchemyUnitOfWork → RequestLogRepository``
    so the middleware depends only on the application-layer port, not on raw
    SQLAlchemy sessions or ORM models.
    """

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()

        # -- Read body non-destructively ------------------------------------
        body_bytes = await request.body()
        body_text: str | None = None
        if body_bytes:
            raw = body_bytes.decode("utf-8", errors="replace")[:_MAX_BODY_BYTES]
            try:
                body_text = json.dumps(json.loads(raw), ensure_ascii=False)
            except (json.JSONDecodeError, ValueError):
                body_text = raw

        # -- Dispatch --------------------------------------------------------
        error_detail: str | None = None
        try:
            response: Response = await call_next(request)
        except Exception as exc:  # pragma: no cover
            error_detail = str(exc)
            raise
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000

        # -- Collect metadata ------------------------------------------------
        status_code: int = response.status_code
        method = request.method
        path = request.url.path
        query = str(request.query_params) or None
        client_ip = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        # Optional: auth dependencies can store the resolved user_id here
        user_id: int | None = getattr(request.state, "user_id", None)

        # -- Console output --------------------------------------------------
        parts = [
            f"{method} {path}",
            f"status={status_code}",
            f"time={elapsed_ms:.1f}ms",
            f"ip={client_ip}",
        ]
        if query:
            parts.insert(1, f"query={query}")
        if user_id:
            parts.append(f"user_id={user_id}")
        if body_text:
            parts.append(f"body={body_text}")
        if error_detail:
            parts.append(f"error={error_detail}")

        log_level = logging.WARNING if status_code >= 400 else logging.INFO
        logger.log(log_level, " | ".join(parts))

        # -- Persist via UnitOfWork (best-effort, never crashes the request) --
        try:
            with SqlAlchemyUnitOfWork(SessionLocal) as uow:
                uow.request_logs.save(
                    method=method,
                    path=path,
                    query_params=query,
                    request_body=body_text,
                    status_code=status_code,
                    process_time_ms=round(elapsed_ms, 2),
                    client_ip=client_ip,
                    user_agent=user_agent,
                    user_id=user_id,
                    error_detail=error_detail,
                )
                uow.commit()
        except Exception as db_exc:  # pragma: no cover
            logger.error("Failed to persist request log: %s", db_exc)

        return response

