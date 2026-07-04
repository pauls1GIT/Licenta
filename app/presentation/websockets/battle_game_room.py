"""GameRoom state entity and in-memory registry.

Pure data — no WebSocket or I/O concerns.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Optional

from fastapi import WebSocket


@dataclass
class GameRoom:
    lobby_id: str
    host_id: int
    language: str
    topic: str
    difficulty: str
    num_questions: int
    max_players: int = 2
    players: dict[int, WebSocket] = field(default_factory=dict)
    usernames: dict[int, str] = field(default_factory=dict)
    questions: list[dict] = field(default_factory=list)
    current_q_index: int = 0
    answers: dict[int, str] = field(default_factory=dict)
    answer_times: dict[int, float] = field(default_factory=dict)
    game_player_ids: set[int] = field(default_factory=set)
    scores: dict[int, int] = field(default_factory=dict)
    q_start_time: float = 0.0
    q_timer_task: Optional[asyncio.Task] = None
    round_advancing: bool = False
    state: str = "WAITING"
    session_db_id: Optional[str] = None

    def lobby_snapshot(self) -> dict:
        return {
            "lobby_id": self.lobby_id,
            "players": list(self.usernames.values()),
            "host": self.usernames.get(self.host_id, ""),
            "max_players": self.max_players,
            "settings": {
                "language": self.language,
                "topic": self.topic,
                "difficulty": self.difficulty,
                "num_questions": self.num_questions,
            },
            "state": self.state,
            "ready_to_start": len(self.players) >= 2 and self.state == "WAITING",
        }

    def scores_by_username(self) -> dict[str, int]:
        ids = self.game_player_ids or set(self.players.keys())
        return {self.usernames[uid]: self.scores.get(uid, 0) for uid in ids if uid in self.usernames}


class BattleRoomRegistry:
    """In-memory registry of active GameRoom instances."""

    def __init__(self) -> None:
        self._rooms: dict[str, GameRoom] = {}

    def get_or_create(
        self,
        lobby_id: str,
        host_id: int,
        language: str,
        topic: str,
        difficulty: str,
        num_questions: int,
        max_players: int = 2,
    ) -> GameRoom:
        if lobby_id not in self._rooms:
            self._rooms[lobby_id] = GameRoom(
                lobby_id, host_id, language, topic, difficulty, num_questions, max_players
            )
        return self._rooms[lobby_id]

    def get(self, lobby_id: str) -> GameRoom | None:
        return self._rooms.get(lobby_id)

    def remove(self, lobby_id: str) -> None:
        self._rooms.pop(lobby_id, None)

