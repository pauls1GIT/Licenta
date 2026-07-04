"""App-wide XP event handler.

This single handler is responsible for *all* XP awards in the system.  It
subscribes to every domain event that may trigger an XP grant, translates
each event into the appropriate ``uow.xp.award(...)`` call, and returns the
XP awarded so callers can include it in API responses.

Keeping all XP policy in one place means:
- The rule "how much XP does action X give?" is answered in exactly one file.
- Use cases stay unaware of XP mechanics; they just emit facts.
- XP rules can be unit-tested by injecting a fake UoW without touching any
  use-case logic.
"""
from __future__ import annotations

from app.domain.domain_constants import (
    FIRST_TRY_CHALLENGE_BONUS,
    FIRST_TRY_LEARN_BONUS,
    MODULE_ALL_FIRST_TRY_BONUS,
    PERFECT_LEARN_BONUS,
)
from app.domain.domain_events import (
    ChallengeCorrectEvent,
    CriterionPassedEvent,
    FriendAcceptedEvent,
    LessonPassedEvent,
    ModuleCompletedEvent,
    ModuleRevisionCompletedEvent,
    ReviewCorrectEvent,
)
from app.application.interfaces.unit_of_work_interface import UnitOfWork


class XpAwardingHandler:
    """Reacts to domain events by calling ``uow.xp.award``.

    One instance is created per request, sharing the same UnitOfWork that the
    originating use case is already using — so XP writes participate in the
    same transaction and are committed (or rolled back) atomically.
    """

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    # ------------------------------------------------------------------
    # Learning plan events
    # ------------------------------------------------------------------

    def on_criterion_passed(self, event: CriterionPassedEvent) -> int:
        """Award XP for the first-ever pass of a module criterion."""
        log = self._uow.xp.award(
            event.user_id,
            "MODULE_CRITERION_PASSED",
            source_id=event.attempt_id,
            metadata={
                "module_id": event.module_id,
                "criterion_id": event.criterion_id,
                "language": event.language,
                "mode": event.mode,
            },
        )
        return log.final_xp

    def on_module_completed(self, event: ModuleCompletedEvent) -> int:
        """Award XP (plus optional all-first-try bonus) for completing a LEARN attempt."""
        bonus = MODULE_ALL_FIRST_TRY_BONUS if event.all_first_try else 0
        log = self._uow.xp.award(
            event.user_id,
            "MODULE_COMPLETED",
            source_id=event.attempt_id,
            bonus_xp=bonus,
            metadata={
                "module_id": event.module_id,
                "language": event.language,
                "all_first_try": event.all_first_try,
            },
        )
        return log.final_xp

    def on_module_revision_completed(self, event: ModuleRevisionCompletedEvent) -> int:
        """Award XP for finishing a REVISION attempt."""
        log = self._uow.xp.award(
            event.user_id,
            "MODULE_REVISION_COMPLETED",
            source_id=event.attempt_id,
            metadata={
                "module_id": event.module_id,
                "language": event.language,
            },
        )
        return log.final_xp

    # ------------------------------------------------------------------
    # Lesson events (legacy one-shot and step-by-step)
    # ------------------------------------------------------------------

    def on_lesson_passed(self, event: LessonPassedEvent) -> int:
        """Award XP for passing a lesson, with perfect and first-try bonuses."""
        perfect = event.score == event.total
        bonus = (
            (PERFECT_LEARN_BONUS if perfect else 0)
            + (FIRST_TRY_LEARN_BONUS if event.first_try else 0)
        )
        log = self._uow.xp.award(
            event.user_id,
            "LEARN_PASS",
            source_id=event.lesson_id,
            bonus_xp=bonus,
            metadata={
                "score": event.score,
                "category": event.category,
                "scenario": event.scenario,
                "language": event.language,
                "difficulty": event.difficulty,
                "theme": event.theme,
                "perfect": perfect,
                "first_try": event.first_try,
                "duration_seconds": event.duration_seconds,
            },
        )
        return log.final_xp

    # ------------------------------------------------------------------
    # Review events
    # ------------------------------------------------------------------

    def on_review_correct(self, event: ReviewCorrectEvent) -> int:
        """Award XP for each spaced-repetition item answered correctly."""
        log = self._uow.xp.award(
            event.user_id,
            "REVIEW_CORRECT",
            source_id=event.review_id,
            metadata={"topic": event.topic, "language": event.language},
        )
        return log.final_xp

    # ------------------------------------------------------------------
    # Social events
    # ------------------------------------------------------------------

    def on_friend_accepted(self, event: FriendAcceptedEvent) -> int:
        """Award XP to one participant when a friend request is accepted."""
        self._uow.xp.award(
            event.user_id,
            "FRIEND_ACCEPTED",
            source_id=str(event.friend_id),
            metadata={"friend_username": event.friend_username},
        )
        return 0  # not surfaced in the API response

    # ------------------------------------------------------------------
    # Challenge events
    # ------------------------------------------------------------------

    def on_challenge_correct(self, event: ChallengeCorrectEvent) -> int:
        """Award XP for a correctly answered challenge."""
        bonus = FIRST_TRY_CHALLENGE_BONUS if event.first_try else 0
        log = self._uow.xp.award(
            event.user_id,
            "CHALLENGE_CORRECT",
            source_id=event.challenge_id,
            bonus_xp=bonus,
            metadata={
                "topic": event.topic,
                "language": event.language,
                "question_type": event.question_type,
                "difficulty": event.difficulty,
                "duration_seconds": event.duration_seconds,
            },
        )
        return log.final_xp

