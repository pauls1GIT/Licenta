"""Composition Root — wires all infrastructure dependencies into use cases.

Uncle Bob's 'Main Component': the dirtiest component in the system, allowed to
cross all architectural boundaries in order to assemble the dependency graph.
"""
from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.application.use_cases.analytics_use_cases import AnalyticsUseCases
from app.application.use_cases.authentication_use_cases import AuthenticationUseCases
from app.application.use_cases.battle_use_cases import BattleLobbyUseCases
from app.application.use_cases.language_practice_use_cases import LanguagePracticeUseCases
from app.application.use_cases.learning_use_cases import LearningUseCases
from app.application.use_cases.learning_plan_use_cases import LearningPlanUseCases
from app.application.use_cases.profile_use_cases import ProfileUseCases
from app.application.use_cases.review_use_cases import ReviewUseCases
from app.application.use_cases.speaking_use_cases import SpeakingUseCases
from app.domain.domain_errors import AuthenticationError
from app.infrastructure.ai.openai_answer_grader import OpenAIAnswerGrader
from app.infrastructure.ai.openai_language_tutor import OpenAILanguageTutor
from app.infrastructure.ai.openai_learning_plan_tutor import OpenAILearningPlanTutor
from app.infrastructure.ai.openai_lesson_generator import OpenAILessonGenerator
from app.infrastructure.ai.openai_realtime import OpenAIRealtimeClient
from app.infrastructure.ai.ai_call_logger import AICallLogger
from app.infrastructure.battle_game_service import SQLAlchemyBattleGame
from app.infrastructure.db.database_session import SessionLocal
from app.infrastructure.learning_plans.module_loader import MODULE_REGISTRY
from app.infrastructure.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.security.passlib_password_hasher import PasslibPasswordHasher
from app.infrastructure.security.jose_token_service import JoseTokenService
from app.infrastructure.sync_event_bus import SyncEventBus
from app.infrastructure.app_settings import Settings, get_settings
from app.application.use_cases.xp_event_handlers import XpAwardingHandler
from app.domain.domain_events import (
    ChallengeCorrectEvent,
    CriterionPassedEvent,
    FriendAcceptedEvent,
    LessonPassedEvent,
    ModuleCompletedEvent,
    ModuleRevisionCompletedEvent,
    ReviewCorrectEvent,
)
from app.presentation.websockets.battle_runtime import BattleRuntime, battle_room_registry

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# Shared AI call logger — one instance for the whole application lifetime.
# Receives a UoW factory so it goes through the proper repo, not raw SQLAlchemy.
_ai_logger = AICallLogger(lambda: SqlAlchemyUnitOfWork(SessionLocal))


# ---------------------------------------------------------------------------
# UoW factory — one fresh UoW (and therefore one DB session) per use-case call
# ---------------------------------------------------------------------------

def get_uow() -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(SessionLocal)


def _build_xp_event_bus(uow: SqlAlchemyUnitOfWork) -> SyncEventBus:
    """Create a SyncEventBus with the XpAwardingHandler wired for every XP-granting event.

    Called once per request, sharing the same UoW so all XP writes are part
    of the same transaction as the triggering use case.
    """
    bus = SyncEventBus()
    handler = XpAwardingHandler(uow)
    bus.subscribe(LessonPassedEvent, handler.on_lesson_passed)
    bus.subscribe(ReviewCorrectEvent, handler.on_review_correct)
    bus.subscribe(FriendAcceptedEvent, handler.on_friend_accepted)
    bus.subscribe(ChallengeCorrectEvent, handler.on_challenge_correct)
    bus.subscribe(CriterionPassedEvent, handler.on_criterion_passed)
    bus.subscribe(ModuleCompletedEvent, handler.on_module_completed)
    bus.subscribe(ModuleRevisionCompletedEvent, handler.on_module_revision_completed)
    return bus


# ---------------------------------------------------------------------------
# Auth helpers — short-lived read-only sessions, no UoW commit needed
# ---------------------------------------------------------------------------

def get_current_user(
    token: str = Depends(oauth2_scheme),
    settings: Settings = Depends(get_settings),
):
    try:
        user_id = JoseTokenService(settings).decode_user_id(token)
    except AuthenticationError:
        raise HTTPException(status_code=401, detail="Invalid token")
    with SqlAlchemyUnitOfWork(SessionLocal) as uow:
        user = uow.users.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user


def get_ws_user(token: str, settings: Settings):
    """Resolve a user for a WebSocket connection from a bearer-token query param."""
    user_id = JoseTokenService(settings).decode_user_id(token)  # raises AuthenticationError
    with SqlAlchemyUnitOfWork(SessionLocal) as uow:
        return uow.users.get_by_id(user_id)


# ---------------------------------------------------------------------------
# Use-case factories
# ---------------------------------------------------------------------------

def get_authentication_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    settings: Settings = Depends(get_settings),
) -> AuthenticationUseCases:
    return AuthenticationUseCases(uow, PasslibPasswordHasher(), JoseTokenService(settings))


def get_profile_use_cases(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> ProfileUseCases:
    return ProfileUseCases(uow, _build_xp_event_bus(uow))


def get_language_practice_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    settings: Settings = Depends(get_settings),
) -> LanguagePracticeUseCases:
    return LanguagePracticeUseCases(uow, OpenAILanguageTutor(settings, ai_logger=_ai_logger), OpenAIAnswerGrader(settings, ai_logger=_ai_logger), _build_xp_event_bus(uow))


def get_learning_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    settings: Settings = Depends(get_settings),
) -> LearningUseCases:
    return LearningUseCases(uow, OpenAILanguageTutor(settings, ai_logger=_ai_logger), OpenAIAnswerGrader(settings, ai_logger=_ai_logger), _build_xp_event_bus(uow))


def get_review_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    settings: Settings = Depends(get_settings),
) -> ReviewUseCases:
    return ReviewUseCases(uow, OpenAIAnswerGrader(settings, ai_logger=_ai_logger), _build_xp_event_bus(uow))


def get_analytics_use_cases(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> AnalyticsUseCases:
    return AnalyticsUseCases(uow)


def get_speaking_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    settings: Settings = Depends(get_settings),
) -> SpeakingUseCases:
    return SpeakingUseCases(uow, OpenAIRealtimeClient(settings))


def get_battle_lobby_use_cases(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> BattleLobbyUseCases:
    return BattleLobbyUseCases(uow, battle_room_registry)


def get_battle_game_port() -> SQLAlchemyBattleGame:
    """Return a BattleGamePort adapter.  Each method manages its own session."""
    return SQLAlchemyBattleGame()


def get_battle_runtime(
    settings: Settings = Depends(get_settings),
    game_port: SQLAlchemyBattleGame = Depends(get_battle_game_port),
) -> BattleRuntime:
    return BattleRuntime(
        battle_room_registry,
        OpenAILanguageTutor(settings, ai_logger=_ai_logger),
        OpenAIAnswerGrader(settings, ai_logger=_ai_logger),
        game_port,
    )


def get_learning_plan_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    settings: Settings = Depends(get_settings),
) -> LearningPlanUseCases:
    return LearningPlanUseCases(
        uow,
        OpenAILearningPlanTutor(settings, ai_logger=_ai_logger),
        MODULE_REGISTRY,
        OpenAILessonGenerator(settings, ai_logger=_ai_logger),
        _build_xp_event_bus(uow),
    )

