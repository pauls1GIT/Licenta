from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.domain.domain_errors import AppError


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error_code": exc.error_code, "message": exc.message, "details": exc.details})
