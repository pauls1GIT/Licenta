"""Output contracts for the Analytics bounded context."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AnalyticsSummaryOutput:
    completed_lessons: int
    completed_challenges: int
    avg_lesson_seconds: int
    avg_challenge_seconds: int
    active_days_last_30: int


@dataclass(frozen=True)
class AdvancedAnalyticsOutput:
    summary: AnalyticsSummaryOutput
    xp_breakdown: list   # list[dict] from xp_repo.breakdown
    mastery: list        # list[dict] from mastery_repo.overview
    strongest_topics: list  # list[dict]
    weakest_topic: dict | None


@dataclass(frozen=True)
class RecommendationOutput:
    recommended_activity: str  # "review" | "challenge" | "lesson"
    priority: int
    reason: str
    review_count: int | None = None
    topic: str | None = None
    language: str | None = None
    difficulty: str | None = None

