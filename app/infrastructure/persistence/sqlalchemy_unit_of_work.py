from __future__ import annotations

from collections.abc import Callable

from sqlalchemy.orm import Session

from app.infrastructure.sqlalchemy_repositories import (
    AnalyticsRepository,
    BattleRepository,
    ChallengeRepository,
    GoalRepository,
    LessonRepository,
    MasteryRepository,
    RequestLogRepository,
    ReviewRepository,
    SocialRepository,
    SpeakingRepository,
    StoryRepository,
    UserRepository,
    XpRepository,
)
from app.infrastructure.learning_plan_repository import SQLAlchemyLearningPlanRepository
from app.infrastructure.module_lesson_repository import SQLAlchemyModuleLessonRepository
from app.infrastructure.ai_call_log_repository import SQLAlchemyAICallLogRepository


class SqlAlchemyUnitOfWork:
    """SQLAlchemy implementation of the application UnitOfWork port.

    Instantiate with a *session factory* (e.g. the SQLAlchemy ``sessionmaker``
    bound to the engine).  On ``__enter__`` it opens a fresh session and wires
    every repository to it so they all share the same transaction.

    Repositories must NOT commit internally — call ``uow.commit()`` once at
    the end of the use case, or let the context-manager auto-rollback on error.

    Example::

        with SqlAlchemyUnitOfWork(session_factory) as uow:
            user = uow.users.get_by_id(user_id)
            uow.commit()
    """

    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory

    # ------------------------------------------------------------------
    # Context-manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "SqlAlchemyUnitOfWork":
        self.session: Session = self._session_factory()
        self._bind_repositories()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type:
            self.rollback()
        self.session.close()

    # ------------------------------------------------------------------
    # Transaction control
    # ------------------------------------------------------------------

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _bind_repositories(self) -> None:
        """Wire every repository to the shared session."""
        self.users = UserRepository(self.session)
        self.social = SocialRepository(self.session)
        self.xp = XpRepository(self.session)
        self.goals = GoalRepository(self.session)
        self.mastery = MasteryRepository(self.session)
        self.review = ReviewRepository(self.session)
        self.lessons = LessonRepository(self.session)
        self.challenges = ChallengeRepository(self.session)
        self.stories = StoryRepository(self.session)
        self.analytics = AnalyticsRepository(self.session)
        self.speaking = SpeakingRepository(self.session)
        self.battle = BattleRepository(self.session)
        self.request_logs = RequestLogRepository(self.session)
        self.learning_plan = SQLAlchemyLearningPlanRepository(self.session)
        self.module_lessons = SQLAlchemyModuleLessonRepository(self.session)
        self.ai_call_logs = SQLAlchemyAICallLogRepository(self.session)
