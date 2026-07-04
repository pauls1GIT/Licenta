"""RoomMessenger — all WebSocket I/O for a single GameRoom.

Single responsibility: send JSON messages to one or all players
in a room, cleaning up dead connections as it goes.
"""
from __future__ import annotations

import json

from app.presentation.websockets.battle_game_room import GameRoom


class RoomMessenger:
    """Handles WebSocket communication for one GameRoom."""

    def __init__(self, room: GameRoom) -> None:
        self._room = room

    async def broadcast(self, msg: dict) -> None:
        payload = json.dumps(msg)
        dead: list[int] = []
        for uid, ws in list(self._room.players.items()):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(uid)
        for uid in dead:
            self._room.players.pop(uid, None)

    async def send_to(self, user_id: int, msg: dict) -> None:
        ws = self._room.players.get(user_id)
        if ws:
            try:
                await ws.send_text(json.dumps(msg))
            except Exception:
                pass

