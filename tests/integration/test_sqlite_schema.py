import os
import sqlite3

import pytest

pytestmark = pytest.mark.integration


def table_names(db_path: str) -> set[str]:
    connection = sqlite3.connect(db_path)
    try:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        return {row[0] for row in rows}
    finally:
        connection.close()


def test_sqlite_database_has_core_tables(sqlite_db_path):
    """Checks that the migrated SQLite DB contains expected core tables.

    Run with:
        TEST_DB_PATH=/path/to/duolingo.db pytest tests/integration/test_sqlite_schema.py
    """
    assert os.path.exists(sqlite_db_path), f"Database not found: {sqlite_db_path}"

    tables = table_names(sqlite_db_path)

    expected_any_user_table = {"users", "user"}
    assert tables & expected_any_user_table, f"No user table found. Tables: {sorted(tables)}"

    # These names match the thesis/database discussion. If your real tables use
    # slightly different names, adjust this set.
    expected_learning_tables = {
        "learning_module_attempts",
        "learning_criterion_progress",
        "learning_telemetry_events",
        "xp_logs",
    }
    assert expected_learning_tables & tables, (
        "No learning/progress tables found. "
        f"Expected one of {sorted(expected_learning_tables)}, got {sorted(tables)}"
    )


def test_users_table_contains_at_least_one_user(sqlite_db_path):
    tables = table_names(sqlite_db_path)
    user_table = "users" if "users" in tables else "user"

    connection = sqlite3.connect(sqlite_db_path)
    try:
        count = connection.execute(f"SELECT COUNT(*) FROM {user_table}").fetchone()[0]
    finally:
        connection.close()

    assert count >= 1
