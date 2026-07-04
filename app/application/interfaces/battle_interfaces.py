from __future__ import annotations

from typing import Any, Protocol


class BattleGamePort(Protocol):
    """Port for in-game battle persistence operations.

    Owned by the application layer; implemented by SQLAlchemyBattleGame in
    infrastructure.  Every method opens and closes its own DB transaction so
    the WebSocket runtime never touches a raw session.
    """

    def start_game(
        self,
        lobby_id: str,
        player_ids: list[int],
        questions: list[dict],
    ) -> str:
        """Persist game start, mark lobby IN_PROGRESS; returns session_db_id."""
        ...

    def finish_game(
        self,
        lobby_id: str,
        session_id: str,
        scores: dict[int, int],
        winner_id: int | None,
    ) -> None:
        """Persist final scores, winner, mark lobby DONE."""
        ...

    def cancel_game(self, lobby_id: str) -> None:
        """Mark lobby CANCELLED (e.g. on unexpected disconnect)."""
        ...

    def award_xp(
        self,
        user_id: int,
        source: str,
        source_id: str | None,
        metadata: dict,
    ) -> int:
        """Award XP for a battle event; returns the final XP awarded."""
        ...


class RoomRegistryPort(Protocol):
    """Read-only view of the in-memory battle room registry.

    The application layer uses this to read room state without holding any
    WebSocket or infrastructure objects.
    """

    def get(self, lobby_id: str) -> Any | None: ...

