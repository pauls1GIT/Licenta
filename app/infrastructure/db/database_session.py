from __future__ import annotations

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.infrastructure.app_settings import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.database_url
    if settings.db_type == "sqlite":
        # SQLite requires check_same_thread=False for use with FastAPI / threading
        return create_engine(url, connect_args={"check_same_thread": False})
    # MSSQL (and any other dialect)
    return create_engine(url, pool_pre_ping=True)


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_session() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Schema is now managed by Alembic migrations.
# Run:  python scripts/migrate.py upgrade head
# Or the app calls alembic.command.upgrade("head") on startup automatically.
