import importlib
import os
from typing import Any

import pytest


def import_from_path(path: str) -> Any:
    """Import `module:attribute`. Used so tests can be adapted from env vars."""
    module_name, attr_name = path.split(":", 1)
    module = importlib.import_module(module_name)
    return getattr(module, attr_name)


@pytest.fixture
def fastapi_app():
    """FastAPI app fixture.

    Override with:
        APP_IMPORT="app.main:app" pytest
    or adjust the default import below.
    """
    app_import = os.getenv("APP_IMPORT", "app.main:app")
    return import_from_path(app_import)


@pytest.fixture
def sqlite_db_path():
    """SQLite DB path for integration tests.

    Override with:
        TEST_DB_PATH=./duolingo.db pytest tests/integration
    """
    return os.getenv("TEST_DB_PATH", "duolingo.db")
