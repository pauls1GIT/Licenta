from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# -- Input contracts ---------------------------------------------------------

@dataclass(frozen=True)
class StartSpeakingSessionInput:
    user_id: int
    language: str
    scenario: str
    difficulty: str | None = None
    voice: str | None = None

@dataclass(frozen=True)
class ConnectSdpInput:
    user_id: int
    session_id: str
    browser_sdp: str
    voice: str

# -- Output contracts ---------------------------------------------------------

@dataclass(frozen=True)
class StartSpeakingOutput:
    session_id: str
    language: str
    scenario: str
    difficulty: str
    voice: str
    instructions: str
    sdp_endpoint: str


@dataclass(frozen=True)
class LogTurnOutput:
    ok: bool
    turn_id: str
    turn_index: int


@dataclass(frozen=True)
class SpeakingTurnOutput:
    turn_index: int
    role: str
    transcript: str
    evaluation_json: str | None
    language_score: float | None
    meaning_score: float | None
    grammar_score: float | None
    created_at: datetime | None


@dataclass(frozen=True)
class SpeakingSessionOutput:
    session_id: str
    language: str
    scenario: str
    difficulty: str
    status: str
    total_turns: int
    turns: list  # list[SpeakingTurnOutput]


@dataclass(frozen=True)
class EndSpeakingOutput:
    ok: bool
    session_id: str
    status: str
