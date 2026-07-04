from __future__ import annotations

from app.domain.domain_errors import AppError, NotFoundError, ValidationError
from app.domain.domain_policies import ensure_difficulty, ensure_language, ensure_topic
from app.application.interfaces.battle_interfaces import RoomRegistryPort
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.battle_contracts import JoinLobbyOutput, LobbyOutput


class BattleLobbyUseCases:
    """Application interactors for battle lobby management."""

    def __init__(self, uow: UnitOfWork, room_registry: RoomRegistryPort) -> None:
        self.uow = uow
        self.room_registry = room_registry

    def _to_response(self, lobby) -> LobbyOutput:
        host = self.uow.users.get_by_id(lobby.host_id)
        host_username = host.username if host else ""
        room = self.room_registry.get(lobby.id)
        players = list(room.usernames.values()) if room else [host_username]
        return LobbyOutput(
            lobby_id=lobby.id,
            code=lobby.code,
            language=lobby.language,
            topic=lobby.topic,
            difficulty=lobby.difficulty,
            num_questions=lobby.num_questions,
            max_players=lobby.max_players,
            status=lobby.status,
            host_username=host_username,
            players=players,
        )

    def create_lobby(self, user, language: str, topic: str, difficulty: str, num_questions: int, max_players: int) -> LobbyOutput:
        language = ensure_language(language)
        topic = ensure_topic(topic)
        difficulty = ensure_difficulty(difficulty)
        with self.uow:
            lobby = self.uow.battle.create_lobby(user.id, language, topic, difficulty, num_questions, max_players)
            self.uow.commit()
            return self._to_response(lobby)

    def join_lobby(self, code: str, user) -> JoinLobbyOutput:
        with self.uow:
            lobby = self.uow.battle.get_lobby_by_code(code)
            if not lobby:
                raise NotFoundError("Lobby")
            if lobby.status != "WAITING":
                raise ValidationError(f"Lobby is {lobby.status}")
            if lobby.host_id == user.id:
                raise ValidationError("You are already the host")
            room = self.room_registry.get(lobby.id)
            if room and len(room.players) >= lobby.max_players:
                raise ValidationError("Lobby is full")
            host = self.uow.users.get_by_id(lobby.host_id)
            return JoinLobbyOutput(
                lobby_id=lobby.id,
                code=lobby.code,
                language=lobby.language,
                topic=lobby.topic,
                difficulty=lobby.difficulty,
                num_questions=lobby.num_questions,
                max_players=lobby.max_players,
                host_username=host.username if host else "",
                status=lobby.status,
            )

    def get_lobby(self, lobby_id: str) -> LobbyOutput:
        with self.uow:
            lobby = self.uow.battle.get_lobby(lobby_id)
            if not lobby:
                raise NotFoundError("Lobby")
            return self._to_response(lobby)

    def require_lobby_for_socket(self, lobby_id: str):
        with self.uow:
            lobby = self.uow.battle.get_lobby(lobby_id)
            if not lobby:
                raise AppError("LOBBY_NOT_FOUND", "Lobby not found", 4004)
            if lobby.status not in {"WAITING", "IN_PROGRESS"}:
                raise ValidationError(f"Lobby is {lobby.status}")
            return lobby
