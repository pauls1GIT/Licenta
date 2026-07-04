from __future__ import annotations

from dataclasses import dataclass

# -- Input contracts ---------------------------------------------------------

@dataclass(frozen=True)
class CreateLobbyInput:
    host_id: int
    language: str
    topic: str
    difficulty: str
    num_questions: int
    max_players: int

@dataclass(frozen=True)
class JoinLobbyInput:
    code: str
    user_id: int
    username: str

# -- Output contracts ---------------------------------------------------------

@dataclass(frozen=True)
class LobbyOutput:
    """Full lobby state including connected players — for host and get_lobby."""
    lobby_id: str
    code: str
    language: str
    topic: str
    difficulty: str
    num_questions: int
    max_players: int
    status: str
    host_username: str
    players: list  # list[str] usernames


@dataclass(frozen=True)
class JoinLobbyOutput:
    """Lobby snapshot returned to a player that just joined (no player list yet)."""
    lobby_id: str
    code: str
    language: str
    topic: str
    difficulty: str
    num_questions: int
    max_players: int
    host_username: str
    status: str
