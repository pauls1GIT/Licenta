from __future__ import annotations

import logging

from app.infrastructure.db.database_session import SessionLocal
from app.infrastructure.sqlalchemy_repositories import BattleRepository, XpRepository

logger = logging.getLogger(__name__)


class SQLAlchemyBattleGame:
    """Implements BattleGamePort using self-contained SQLAlchemy sessions.

    Each public method opens a fresh session, commits (or rolls back on
    exception), and closes it.  This makes it safe to call from async
    WebSocket event handlers without surfacing a raw Session to the caller.
    """

    def start_game(
        self,
        lobby_id: str,
        player_ids: list[int],
        questions: list[dict],
    ) -> str:
        """Create the battle session row and mark the lobby IN_PROGRESS.

        Returns the session DB id.
        """
        db = SessionLocal()
        try:
            battles = BattleRepository(db)
            session = battles.create_session(lobby_id, player_ids, questions)
            battles.update_lobby_status(lobby_id, "IN_PROGRESS")
            return session.id
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def finish_game(
        self,
        lobby_id: str,
        session_id: str,
        scores: dict[int, int],
        winner_id: int | None,
    ) -> None:
        """Persist final scores, winner, and mark the lobby DONE."""
        db = SessionLocal()
        try:
            battles = BattleRepository(db)
            battles.finish_session(session_id, scores, winner_id)
            battles.update_lobby_status(lobby_id, "DONE")
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def cancel_game(self, lobby_id: str) -> None:
        """Mark the lobby CANCELLED (e.g. on unexpected disconnect)."""
        db = SessionLocal()
        try:
            BattleRepository(db).update_lobby_status(lobby_id, "CANCELLED")
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def award_xp(
        self,
        user_id: int,
        source: str,
        source_id: str | None,
        metadata: dict,
    ) -> int:
        """Award XP for a battle event and return the final XP granted."""
        db = SessionLocal()
        try:
            log = XpRepository(db).award(
                user_id, source, source_id=source_id, metadata=metadata
            )
            return log.final_xp
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

