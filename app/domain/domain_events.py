"""Domain events — pure value objects that describe things that happened.

Rules:
- Frozen dataclasses only (no logic, no dependencies).
- Named in the past tense: something *has already happened*.
- All fields are primitive types or other domain value objects.
- The application layer dispatches these; infrastructure reacts to them.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainEvent:
    """Marker base class for all domain events."""


# ---------------------------------------------------------------------------
# Learning Plan events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CriterionPassedEvent(DomainEvent):
    """Emitted the first time a user passes a specific criterion inside a module."""

    user_id: int
    module_id: str
    criterion_id: str
    language: str
    mode: str        # "LEARN" | "REVISION"
    attempt_id: str


@dataclass(frozen=True)
class ModuleCompletedEvent(DomainEvent):
    """Emitted when a user completes all criteria of a module in LEARN mode."""

    user_id: int
    module_id: str
    language: str
    attempt_id: str
    all_first_try: bool   # True when every criterion was passed on the very first attempt


@dataclass(frozen=True)
class ModuleRevisionCompletedEvent(DomainEvent):
    """Emitted when a user finishes a REVISION attempt of a module."""

    user_id: int
    module_id: str
    language: str
    attempt_id: str


# ---------------------------------------------------------------------------
# Legacy / Step lesson events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LessonPassedEvent(DomainEvent):
    """Emitted when a user passes a lesson (legacy one-shot or step-by-step)."""

    user_id: int
    lesson_id: str       # legacy session id or step attempt id
    language: str
    category: str        # "GENERAL_NOTIONS" | "REAL_SCENARIOS"
    difficulty: str
    score: int           # number of correct answers
    total: int           # total number of questions
    first_try: bool      # True when this was the user's very first attempt
    scenario: str | None = None
    theme: str | None = None
    duration_seconds: int = 0


# ---------------------------------------------------------------------------
# Review events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ReviewCorrectEvent(DomainEvent):
    """Emitted once for every spaced-repetition item answered correctly."""

    user_id: int
    review_id: str
    topic: str
    language: str


# ---------------------------------------------------------------------------
# Social events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FriendAcceptedEvent(DomainEvent):
    """Emitted for each participant when a friend request is accepted.

    Published twice (once per user) so both the requester and the receiver
    receive their XP independently.
    """

    user_id: int
    friend_id: int
    friend_username: str


# ---------------------------------------------------------------------------
# Challenge events
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ChallengeCorrectEvent(DomainEvent):
    """Emitted when a challenge is answered correctly."""

    user_id: int
    challenge_id: str
    topic: str
    language: str
    question_type: str
    difficulty: str
    first_try: bool
    duration_seconds: int = 0


