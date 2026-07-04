from __future__ import annotations

from fastapi import APIRouter

from app.presentation.api.controllers import (
    analytics_controller as analytics,
    auth_controller as auth,
    battle_controller as battle,
    learning_controller as learning,
    learning_plan_controller as learning_plan,
    practice_controller as practice,
    profile_controller as profile,
    review_controller as review,
    speaking_controller as speaking,
    system_controller as system,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(analytics.router)
api_router.include_router(practice.router)
api_router.include_router(review.router)
api_router.include_router(learning.router)
api_router.include_router(speaking.router)
api_router.include_router(battle.router)
api_router.include_router(learning_plan.router)
