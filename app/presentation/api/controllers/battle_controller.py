from __future__ import annotations

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from app.presentation.websockets.battle_room_messenger import RoomMessenger
from app.application.use_cases.battle_use_cases import BattleLobbyUseCases
from app.domain.domain_errors import AppError, AuthenticationError
from app.infrastructure.app_settings import Settings, get_settings
from app.presentation.api.composition_root import (
    get_battle_lobby_use_cases,
    get_battle_runtime,
    get_current_user,
    get_ws_user,
)
from app.presentation.api.api_request_models import CreateLobbyRequest
from app.application.contracts.battle_contracts import JoinLobbyOutput, LobbyOutput
from app.presentation.websockets.battle_runtime import BattleRuntime, battle_room_registry

router = APIRouter(prefix="/battle", tags=["battle"])


@router.post("/lobby", response_model=LobbyOutput)
def create_lobby(body: CreateLobbyRequest, user=Depends(get_current_user), use_cases: BattleLobbyUseCases = Depends(get_battle_lobby_use_cases)):
    return use_cases.create_lobby(user, body.language, body.topic, body.difficulty, body.num_questions, body.max_players)


@router.post("/lobby/{code}/join", response_model=JoinLobbyOutput)
def join_lobby(code: str, user=Depends(get_current_user), use_cases: BattleLobbyUseCases = Depends(get_battle_lobby_use_cases)):
    return use_cases.join_lobby(code, user)


@router.get("/lobby/{lobby_id}", response_model=LobbyOutput)
def get_lobby(lobby_id: str, user=Depends(get_current_user), use_cases: BattleLobbyUseCases = Depends(get_battle_lobby_use_cases)):
    return use_cases.get_lobby(lobby_id)


@router.websocket("/ws/{lobby_id}")
async def battle_ws(
    lobby_id: str,
    websocket: WebSocket,
    token: str = Query(...),
    settings: Settings = Depends(get_settings),
    use_cases: BattleLobbyUseCases = Depends(get_battle_lobby_use_cases),
    runtime: BattleRuntime = Depends(get_battle_runtime),
):
    await websocket.accept()

    # --- Authentication ---
    try:
        user = get_ws_user(token, settings)
    except AuthenticationError:
        user = None
    if not user:
        await websocket.send_json({"event": "error", "data": {"message": "Invalid token"}})
        await websocket.close(code=4001)
        return

    # --- Lobby validation ---
    try:
        lobby = use_cases.require_lobby_for_socket(lobby_id)
    except AppError as exc:
        await websocket.send_json({"event": "error", "data": {"message": exc.message}})
        await websocket.close(code=4004)
        return

    # --- Room setup ---
    room = battle_room_registry.get_or_create(
        lobby_id, lobby.host_id, lobby.language, lobby.topic,
        lobby.difficulty, lobby.num_questions, lobby.max_players,
    )
    if user.id not in room.players and len(room.players) >= room.max_players:
        await websocket.send_json({"event": "error", "data": {"message": "Lobby is full"}})
        await websocket.close(code=4003)
        return
    room.players[user.id] = websocket
    room.usernames[user.id] = user.username
    room.scores.setdefault(user.id, 0)

    messenger = RoomMessenger(room)
    await messenger.broadcast({"event": "lobby_update", "data": room.lobby_snapshot()})

    try:
        while True:
            try:
                msg = await websocket.receive_json()
            except Exception:
                await messenger.send_to(user.id, {"event": "error", "data": {"message": "Invalid JSON"}})
                continue

            action = msg.get("action")

            if action == "ready":
                if user.id != room.host_id:
                    await messenger.send_to(user.id, {"event": "error", "data": {"message": "Only the host can start"}})
                    continue

                if room.state != "WAITING":
                    await messenger.send_to(user.id, {"event": "error", "data": {"message": "Game already started"}})
                    continue

                await runtime.start_game(room)

            elif action == "answer":
                await runtime.handle_answer(room, user.id, msg.get("data", {}))

            else:
                await messenger.send_to(user.id, {"event": "error", "data": {"message": f"Unknown action: {action}"}})
    except WebSocketDisconnect:
        pass
    finally:
        await runtime.handle_disconnect(room, user.id)
        if not room.players:
            battle_room_registry.remove(lobby_id)

