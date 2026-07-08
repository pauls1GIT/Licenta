"""BattleRuntime — thin orchestrator for a real-time battle game session.

Responsibilities (one each, delegated down):
  - Game-flow coordination  (start → questions → rounds → end)
  - Timer lifecycle          (asyncio tasks per question)
  - Disconnect handling

NOT responsible for:
  - WebSocket I/O            → RoomMessenger
  - Scoring rules            → BattleScoreCalculator
  - State storage            → GameRoom / BattleRoomRegistry
"""
from __future__ import annotations

import asyncio
import logging
import time

from app.application.interfaces.battle_interfaces import BattleGamePort
from app.application.interfaces.external_service_gateways import AnswerGrader
from app.presentation.websockets.battle_game_room import BattleRoomRegistry, GameRoom
from app.presentation.websockets.battle_room_messenger import RoomMessenger
from app.presentation.websockets.battle_score_calculator import (
    QUESTION_TIME_LIMIT,
    BattleScoreCalculator,
)

logger = logging.getLogger(__name__)

RESULTS_PAUSE = 3.0
GAME_START_COUNTDOWN = 3

# Re-export so existing imports from this module keep working.
__all__ = ["BattleRuntime", "BattleRoomRegistry", "battle_room_registry"]

battle_room_registry = BattleRoomRegistry()


class BattleRuntime:
    def __init__(
        self,
        registry: BattleRoomRegistry,
        question_provider,
        grader: AnswerGrader,
        game_port: BattleGamePort,
    ) -> None:
        self._registry = registry
        self._question_provider = question_provider
        self._grader = grader
        self._game_port = game_port
        self._scorer = BattleScoreCalculator()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def start_game(self, room: GameRoom) -> None:
        msg = RoomMessenger(room)
        if room.state != "WAITING" or len(room.players) < 2:
            await msg.send_to(room.host_id, {"event": "error", "data": {"message": "Need at least 2 players to start."}})
            return

        room.game_player_ids = set(room.players.keys())
        room.state = "GENERATING"
        await msg.broadcast({"event": "game_starting", "data": {"num_questions": room.num_questions, "countdown": GAME_START_COUNTDOWN}})

        try:
            room.questions = await asyncio.to_thread(
                self._question_provider.battle_questions,
                room.language, room.topic, room.difficulty, room.num_questions,
            )
        except Exception as exc:
            room.state = "WAITING"
            await msg.broadcast({"event": "error", "data": {"message": f"Question generation failed: {exc}"}})
            return

        for uid in room.players:
            room.scores[uid] = 0

        try:
            room.session_db_id = self._game_port.start_game(
                room.lobby_id, list(room.players.keys()), room.questions
            )
        except Exception as exc:
            logger.error("DB error during battle start: %s", exc)

        room.state = "IN_PROGRESS"
        await asyncio.sleep(GAME_START_COUNTDOWN)
        await self._send_current_question(room)

    async def handle_answer(self, room: GameRoom, user_id: int, data: dict) -> None:
        msg = RoomMessenger(room)
        if room.state != "IN_PROGRESS":
            await msg.send_to(user_id, {"event": "error", "data": {"message": "Game is not in progress"}})
            return
        if int(data.get("index", -1)) != room.current_q_index:
            await msg.send_to(user_id, {"event": "error", "data": {"message": "Stale or invalid question index"}})
            return
        if user_id in room.answers:
            await msg.send_to(user_id, {"event": "error", "data": {"message": "Already answered"}})
            return

        room.answers[user_id] = str(data.get("answer", ""))
        room.answer_times[user_id] = time.monotonic()
        await msg.send_to(user_id, {"event": "answer_ack", "data": {"index": room.current_q_index}})

        if len(room.answers) >= len(room.players) and not room.round_advancing:
            await self._advance_round(room)

    async def handle_disconnect(self, room: GameRoom, user_id: int) -> None:
        room.players.pop(user_id, None)
        msg = RoomMessenger(room)

        if room.state == "IN_PROGRESS":
            if not room.players:
                if room.q_timer_task and not room.q_timer_task.done():
                    room.q_timer_task.cancel()
                try:
                    self._game_port.cancel_game(room.lobby_id)
                except Exception as exc:
                    logger.error("DB error cancelling battle: %s", exc)
                return
            await msg.broadcast({"event": "opponent_left", "data": {"username": room.usernames.get(user_id, "")}})
            if not room.round_advancing and user_id not in room.answers and len(room.answers) >= len(room.players):
                await self._advance_round(room)

        elif room.state == "WAITING":
            room.usernames.pop(user_id, None)
            await msg.broadcast({"event": "lobby_update", "data": room.lobby_snapshot()})

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _send_current_question(self, room: GameRoom) -> None:
        if room.current_q_index >= len(room.questions):
            await self._end_game(room)
            return

        room.answers.clear()
        room.answer_times.clear()
        room.round_advancing = False

        question = dict(room.questions[room.current_q_index])
        question.pop("answer", None)
        question["index"] = room.current_q_index
        question["total"] = len(room.questions)
        room.q_start_time = time.monotonic()

        if room.q_timer_task and not room.q_timer_task.done():
            room.q_timer_task.cancel()
        room.q_timer_task = asyncio.create_task(
            self._question_timer(room, room.current_q_index)
        )

        msg = RoomMessenger(room)
        await msg.broadcast({"event": "question", "data": {"question": question, "time_limit": QUESTION_TIME_LIMIT}})

    async def _question_timer(self, room: GameRoom, index: int) -> None:
        try:
            await asyncio.sleep(QUESTION_TIME_LIMIT)
        except asyncio.CancelledError:
            return

        if (
                room.state == "IN_PROGRESS"
                and room.current_q_index == index
                and not room.round_advancing
        ):
            # The timer is now executing the round advancement itself.
            # Clear the reference so _advance_round does not cancel this task.
            if room.q_timer_task is asyncio.current_task():
                room.q_timer_task = None

            await self._advance_round(room)

    async def _advance_round(self, room: GameRoom) -> None:
        if room.round_advancing:
            return
        room.round_advancing = True

        if room.q_timer_task and not room.q_timer_task.done():
            room.q_timer_task.cancel()

        question = room.questions[room.current_q_index]
        correct_answer = str(question.get("answer", ""))
        q_type = str(question.get("type", "TRANSLATE"))

        per_player: dict[str, dict] = {}
        for uid in room.game_player_ids or set(room.players.keys()):
            submitted = room.answers.get(uid)
            is_correct = False
            points = 0

            if submitted is not None:
                is_correct = self._grader.check(submitted, correct_answer, q_type)
                elapsed = max(0.0, room.answer_times.get(uid, time.monotonic()) - room.q_start_time)
                points = self._scorer.calculate_points(
                    is_correct=is_correct,
                    elapsed=elapsed,
                    difficulty=room.difficulty,
                )
                room.scores[uid] = room.scores.get(uid, 0) + points

            per_player[room.usernames.get(uid, f"player_{uid}")] = {
                "answer": submitted,
                "correct": is_correct,
                "points": points,
                "score": room.scores.get(uid, 0),
            }

        msg = RoomMessenger(room)
        await msg.broadcast({
            "event": "round_result",
            "data": {
                "index": room.current_q_index,
                "correct_answer": correct_answer,
                "results": per_player,
                "scores": room.scores_by_username(),
                "is_last": room.current_q_index + 1 >= len(room.questions),
            },
        })

        room.current_q_index += 1
        await asyncio.sleep(RESULTS_PAUSE)
        await self._send_current_question(room)

    async def _end_game(self, room: GameRoom) -> None:
        room.state = "DONE"
        if room.q_timer_task and not room.q_timer_task.done():
            room.q_timer_task.cancel()

        scores = {uid: room.scores.get(uid, 0) for uid in (room.game_player_ids or set(room.players.keys()))}
        winner_id = max(scores, key=lambda uid: scores[uid]) if scores else None
        xp_awarded: dict[str, int] = {}

        try:
            if room.session_db_id:
                self._game_port.finish_game(room.lobby_id, room.session_db_id, scores, winner_id)
            else:
                self._game_port.cancel_game(room.lobby_id)

            for uid in scores:
                source = "BATTLE_WIN" if uid == winner_id else "BATTLE_PLAYED"
                final_xp = self._game_port.award_xp(
                    uid,
                    source,
                    source_id=room.session_db_id,
                    metadata={
                        "language": room.language,
                        "topic": room.topic,
                        "difficulty": room.difficulty,
                        "score": scores[uid],
                        "won": uid == winner_id,
                    },
                )
                xp_awarded[room.usernames.get(uid, f"player_{uid}")] = final_xp
        except Exception as exc:
            logger.error("DB error during battle game end: %s", exc)

        msg = RoomMessenger(room)
        await msg.broadcast({
            "event": "game_over",
            "data": {
                "winner": room.usernames.get(winner_id) if winner_id else None,
                "scores": room.scores_by_username(),
                "xp_awarded": xp_awarded,
            },
        })
