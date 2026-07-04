from __future__ import annotations

from app.domain.domain_errors import NotFoundError, ValidationError
from app.domain.domain_policies import ensure_difficulty, ensure_language
from app.application.interfaces.external_service_gateways import RealtimeClient
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.speaking_contracts import (
    EndSpeakingOutput,
    LogTurnOutput,
    SpeakingSessionOutput,
    SpeakingTurnOutput,
    StartSpeakingOutput,
)


class SpeakingUseCases:
    """Application interactors for realtime speaking sessions."""

    def __init__(self, uow: UnitOfWork, realtime: RealtimeClient) -> None:
        self.uow = uow
        self.realtime = realtime

    def build_instructions(self, language: str, scenario: str, difficulty: str) -> str:
        return f"""
You are a friendly, patient, and highly interactive audio language tutor.
You are teaching the learner {language}.
The practice scenario is: {scenario}.
The learner's difficulty level is: {difficulty}.
Speak mostly in English. Keep responses short and natural for audio.
Ask one question at a time. Stay focused on the scenario.
Correct the most important 1-2 mistakes gently, provide a corrected sentence, then ask the learner to reuse it.
Start by greeting the learner in {language}, briefly introducing the scenario, and asking the first simple question.
""".strip()

    def start(self, user_id: int, language: str, scenario: str, difficulty: str | None, voice: str | None) -> StartSpeakingOutput:
        language = ensure_language(language)
        scenario = scenario.strip().lower()
        if not scenario:
            raise ValidationError("Scenario required")
        difficulty = ensure_difficulty((difficulty or "easy").lower())
        voice = (voice or "marin").strip().lower()
        instructions = self.build_instructions(language, scenario, difficulty)
        with self.uow:
            session = self.uow.speaking.create_session(user_id, language, scenario, difficulty, instructions)
            self.uow.commit()
            return StartSpeakingOutput(
                session_id=session.id,
                language=session.language,
                scenario=session.scenario,
                difficulty=session.difficulty,
                voice=voice,
                instructions=instructions,
                sdp_endpoint=f"/api/speaking/realtime/sdp/{session.id}?voice={voice}",
            )

    def connect_sdp(self, user_id: int, session_id: str, browser_sdp: str, voice: str) -> str:
        with self.uow:
            session = self.uow.speaking.get_session(session_id, user_id)
            if not session or session.status != "ACTIVE":
                raise NotFoundError("Speaking session")
            return self.realtime.connect(browser_sdp, session.instructions, voice)

    def log_turn(self, user_id: int, session_id: str, role: str, transcript: str, evaluation: dict | None) -> LogTurnOutput:
        with self.uow:
            session = self.uow.speaking.get_session(session_id, user_id)
            if not session:
                raise NotFoundError("Speaking session")
            turn = self.uow.speaking.save_turn(session, role, transcript, evaluation)
            self.uow.commit()
            return LogTurnOutput(ok=True, turn_id=turn.id, turn_index=turn.turn_index)

    def get_session(self, user_id: int, session_id: str) -> SpeakingSessionOutput:
        with self.uow:
            session = self.uow.speaking.get_session(session_id, user_id)
            if not session:
                raise NotFoundError("Speaking session")
            turns = self.uow.speaking.turns_for_session(session.id)
            return SpeakingSessionOutput(
                session_id=session.id,
                language=session.language,
                scenario=session.scenario,
                difficulty=session.difficulty,
                status=session.status,
                total_turns=session.total_turns,
                turns=[
                    SpeakingTurnOutput(
                        turn_index=turn.turn_index,
                        role=turn.role,
                        transcript=turn.transcript,
                        evaluation_json=turn.evaluation_json,
                        language_score=turn.language_score,
                        meaning_score=turn.meaning_score,
                        grammar_score=turn.grammar_score,
                        created_at=turn.created_at,
                    )
                    for turn in turns
                ],
            )

    def end(self, user_id: int, session_id: str) -> EndSpeakingOutput:
        with self.uow:
            session = self.uow.speaking.get_session(session_id, user_id)
            if not session:
                raise NotFoundError("Speaking session")
            self.uow.speaking.end_session(session)
            self.uow.commit()
            return EndSpeakingOutput(ok=True, session_id=session.id, status="ENDED")
