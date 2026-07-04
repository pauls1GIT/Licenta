from __future__ import annotations

import logging
import logging.config
import logging.handlers
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig

from app.domain.domain_errors import AppError
from app.infrastructure.app_settings import get_settings
from app.presentation.api.api_error_handlers import app_error_handler
from app.presentation.api.api_logging_middleware import VerboseRequestLoggingMiddleware
from app.presentation.api.api_router import api_router


_PROJECT_ROOT = Path(__file__).resolve().parent.parent

_LOG_DIR = _PROJECT_ROOT / "logs"
_LOG_DIR.mkdir(exist_ok=True)

_LOGGING_CONFIG: dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
            "stream": "ext://sys.stdout",
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "formatter": "verbose",
            "filename": str(_LOG_DIR / "app.log"),
            "maxBytes": 10 * 1024 * 1024,  # 10 MB per file
            "backupCount": 5,
            "encoding": "utf-8",
        },
    },
    "loggers": {
        # Application loggers
        "app": {"handlers": ["console", "file"], "level": "DEBUG", "propagate": False},
        # SQLAlchemy — echo every SQL statement
        "sqlalchemy.engine": {"handlers": ["console", "file"], "level": "INFO", "propagate": False},
        # Uvicorn access & error logs
        "uvicorn": {"handlers": ["console", "file"], "level": "DEBUG", "propagate": False},
        "uvicorn.access": {"handlers": ["console", "file"], "level": "DEBUG", "propagate": False},
        "uvicorn.error": {"handlers": ["console", "file"], "level": "DEBUG", "propagate": False},
    },
    "root": {
        "handlers": ["console", "file"],
        "level": "INFO",
    },
}


def configure_logging() -> None:
    logging.config.dictConfig(_LOGGING_CONFIG)


def run_migrations() -> None:
    """Apply all pending Alembic migrations (safe to call on every startup)."""
    alembic_ini = _PROJECT_ROOT / "alembic.ini"
    alembic_cfg = AlembicConfig(str(alembic_ini))
    alembic_cfg.set_main_option("script_location", str(_PROJECT_ROOT / "migrations"))
    alembic_command.upgrade(alembic_cfg, "head")


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    run_migrations()
    app = FastAPI(title="Language Learning API", version="1.0.0")
    app.add_exception_handler(AppError, app_error_handler)
    app.add_middleware(VerboseRequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=port,
        reload=True,
        log_config=_LOGGING_CONFIG,
    )
