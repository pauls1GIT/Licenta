from __future__ import annotations

from typing import Protocol

from app.application.interfaces.repository_interfaces import (
    AICallLogRepository,
    AnalyticsRepository,
    BattleRepository,
    ChallengeRepository,
    GoalRepository,
    LearningPlanRepository,
    LessonRepository,
    MasteryRepository,
    ModuleLessonRepository,
    RequestLogRepository,
    ReviewRepository,
    SocialRepository,
    SpeakingRepository,
    StoryRepository,
    UserRepository,
    XpRepository,
)


class UnitOfWork(Protocol):
    """Transaction boundary owned by the application layer.

    The UoW is the single entry-point to ALL repositories.  Every repository
    attribute shares the same underlying session so writes are committed (or
    rolled back) atomically at the end of the use case.

    Usage::

        with uow:
            user = uow.users.get_by_id(user_id)
            uow.users.create(username, password_hash)
            uow.commit()

    Repositories must NOT call session.commit() internally — only the UoW
    commits.  Individual repos stage changes; the UoW flushes them.
    """

    # --- Repository access points ---
    users: UserRepository
    social: SocialRepository
    xp: XpRepository
    goals: GoalRepository
    mastery: MasteryRepository
    review: ReviewRepository
    lessons: LessonRepository
    challenges: ChallengeRepository
    stories: StoryRepository
    analytics: AnalyticsRepository
    speaking: SpeakingRepository
    battle: BattleRepository
    request_logs: RequestLogRepository
    learning_plan: LearningPlanRepository
    module_lessons: ModuleLessonRepository
    ai_call_logs: AICallLogRepository

    # --- Transaction control ---
    def commit(self) -> None: ...
    def rollback(self) -> None: ...

    # --- Context-manager support ---
    def __enter__(self) -> "UnitOfWork": ...
    def __exit__(self, exc_type, exc_val, exc_tb) -> None: ...
