from __future__ import annotations

from fastapi import APIRouter, Depends

from app.application.use_cases.analytics_use_cases import AnalyticsUseCases
from app.presentation.api.composition_root import get_current_user, get_analytics_use_cases

router = APIRouter(tags=["analytics"])


@router.get("/analytics/summary")
def analytics_summary(
    user=Depends(get_current_user),
    use_cases: AnalyticsUseCases = Depends(get_analytics_use_cases),
):
    """Basic analytics: completed lessons/challenges, avg durations, active days."""
    return use_cases.summary(user.id)


@router.get("/analytics/advanced")
def analytics_advanced(
    user=Depends(get_current_user),
    use_cases: AnalyticsUseCases = Depends(get_analytics_use_cases),
):
    """Advanced analytics: includes mastery overview, weakest/strongest topics, XP breakdown."""
    return use_cases.advanced(user.id)


@router.get("/analytics/recommendation")
def analytics_recommendation(
    user=Depends(get_current_user),
    use_cases: AnalyticsUseCases = Depends(get_analytics_use_cases),
):
    """Returns the next recommended activity based on due reviews, daily goal, and mastery."""
    return use_cases.recommendation_next(user.id)

