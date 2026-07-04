"""
Database migration helper script.

Usage (run from project root):
    python scripts/migrate.py upgrade head          # apply all pending migrations
    python scripts/migrate.py downgrade -1          # roll back one migration
    python scripts/migrate.py revision "add column" # create a new auto-generated migration
    python scripts/migrate.py current               # show current migration version
    python scripts/migrate.py history               # show migration history
"""
from __future__ import annotations

import sys
from pathlib import Path

# Make sure we can import app.* from the project root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig


def get_config() -> AlembicConfig:
    root = Path(__file__).resolve().parents[1]
    cfg = AlembicConfig(str(root / "alembic.ini"))
    return cfg


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(0)

    cfg = get_config()
    cmd = args[0]

    if cmd == "upgrade":
        target = args[1] if len(args) > 1 else "head"
        print(f"Upgrading to: {target}")
        alembic_command.upgrade(cfg, target)

    elif cmd == "downgrade":
        target = args[1] if len(args) > 1 else "-1"
        print(f"Downgrading to: {target}")
        alembic_command.downgrade(cfg, target)

    elif cmd == "revision":
        message = args[1] if len(args) > 1 else "auto migration"
        print(f"Generating migration: {message!r}")
        alembic_command.revision(cfg, message=message, autogenerate=True)

    elif cmd == "current":
        alembic_command.current(cfg, verbose=True)

    elif cmd == "history":
        alembic_command.history(cfg, verbose=True)

    elif cmd == "heads":
        alembic_command.heads(cfg, verbose=True)

    else:
        print(f"Unknown command: {cmd!r}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()

