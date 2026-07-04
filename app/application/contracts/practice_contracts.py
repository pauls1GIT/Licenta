from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

# -- Input contracts ---------------------------------------------------------

@dataclass(frozen=True)
class PracticeInput:
    language: str
    topic: str

@dataclass(frozen=True)
class GenerateChallengeInput:
    user_id: int
    language: str
    topic: str
    difficulty: str = "medium"

@dataclass(frozen=True)
class GenerateAdaptiveChallengeInput:
    user_id: int
    language: str
    topic: str | None = None

@dataclass(frozen=True)
class SubmitChallengeInput:
    user_id: int
    challenge_id: str
    answer: str

@dataclass(frozen=True)
class StoryMessageInput:
    user_id: int
    story_id: str
    user_input: str

@dataclass(frozen=True)
class AnalyzeSentenceInput:
    language: str
    text: str

# -- Output contracts ---------------------------------------------------------

@dataclass(frozen=True)
class LeaderboardOutput:
    range_days: int
    results: list  # list[dict] — raw leaderboard rows from the repo


@dataclass(frozen=True)
class PracticeOutput:
    content: str


@dataclass(frozen=True)
class ChallengeOutput:
    challenge_id: str
    type: str
    prompt: str
    difficulty: str


@dataclass(frozen=True)
class SubmitChallengeOutput:
    correct: bool
    xp_awarded: int
    answer: str


@dataclass(frozen=True)
class StoryStartOutput:
    story_id: str
    assistant: str


@dataclass(frozen=True)
class StoryMessageOutput:
    assistant: str


@dataclass(frozen=True)
class SentenceAnalysisOutput:
    analysis: str

