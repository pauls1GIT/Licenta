"""Input / Request Models for the HTTP API (Uncle Bob: Request Model layer)."""
from __future__ import annotations

from typing import List, Optional, Union
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class FriendRequestCreate(BaseModel):
    username: str = Field(min_length=1, max_length=100)


class FriendRequestRespond(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    accept: bool


class DailyGoalRequest(BaseModel):
    xp_goal: int = Field(ge=1, le=10000)
    lessons_goal: int = Field(ge=1, le=50)


class PracticeRequest(BaseModel):
    language: str
    topic: str


class ChallengeGenerateRequest(BaseModel):
    language: str
    topic: str
    difficulty: Optional[str] = "medium"


class AdaptiveChallengeGenerateRequest(BaseModel):
    language: str
    topic: Optional[str] = None


class ChallengeSubmitRequest(BaseModel):
    challenge_id: str
    answer: str


class StoryStartRequest(BaseModel):
    language: str


class StoryMessageRequest(BaseModel):
    story_id: str
    user_input: str


class SentenceAnalyzeRequest(BaseModel):
    language: str
    text: str = Field(min_length=1, max_length=500)


class LearnAnswer(BaseModel):
    q_index: int
    answer: Union[str, bool, int, List[str]]


class LearnRequest(BaseModel):
    language: Optional[str] = None
    category: Optional[str] = None
    scenario: Optional[str] = None
    difficulty: Optional[str] = "medium"
    lesson_id: Optional[str] = None
    answers: Optional[List[LearnAnswer]] = None


class LessonStartRequest(BaseModel):
    language: str
    category: str
    scenario: Optional[str] = None
    difficulty: Optional[str] = "adaptive"


class LessonAnswerRequest(BaseModel):
    attempt_id: str
    question_index: int
    answer: Union[str, bool, int, List[str]]


class LessonRetryRequest(BaseModel):
    attempt_id: str


class ReviewSubmitItem(BaseModel):
    review_id: str
    answer: str


class ReviewSubmitRequest(BaseModel):
    items: List[ReviewSubmitItem]


class SpeakingRealtimeStartRequest(BaseModel):
    language: str
    scenario: str = Field(min_length=1, max_length=50)
    difficulty: Optional[str] = "easy"
    voice: Optional[str] = "marin"


class SpeakingRealtimeEndRequest(BaseModel):
    session_id: str


class SpeakingTurnLogRequest(BaseModel):
    session_id: str
    role: str
    transcript: str
    evaluation: Optional[dict] = None


class CreateLobbyRequest(BaseModel):
    language: str
    topic: str
    difficulty: str = "medium"
    num_questions: int = Field(default=5, ge=3, le=20)
    max_players: int = Field(default=2, ge=2, le=8)

