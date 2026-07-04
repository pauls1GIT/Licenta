from __future__ import annotations

from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.analytics_contracts import (
    AdvancedAnalyticsOutput,
    AnalyticsSummaryOutput,
    RecommendationOutput,
)


class AnalyticsUseCases:
    """Application interactors for analytics and recommendations."""

    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    def summary(self, user_id: int) -> AnalyticsSummaryOutput:
        with self.uow:
            data = self.uow.analytics.summary(user_id)
        return AnalyticsSummaryOutput(**data)

    def advanced(self, user_id: int) -> AdvancedAnalyticsOutput:
        with self.uow:
            return AdvancedAnalyticsOutput(
                summary=AnalyticsSummaryOutput(**self.uow.analytics.summary(user_id)),
                xp_breakdown=self.uow.xp.breakdown(user_id),
                mastery=self.uow.mastery.overview(user_id),
                strongest_topics=self.uow.mastery.strongest(user_id),
                weakest_topic=self.uow.mastery.weakest(user_id),
            )

    def recommendation_next(self, user_id: int) -> RecommendationOutput:
        with self.uow:
            due = self.uow.review.due_items(user_id, limit=1)
            if due:
                return RecommendationOutput(
                    recommended_activity="review",
                    priority=1,
                    reason="You have due review items",
                    review_count=len(due),
                )
            weak = self.uow.mastery.weakest(user_id)
            if weak:
                return RecommendationOutput(
                    recommended_activity="challenge",
                    priority=2,
                    reason="Practice your weakest topic",
                    topic=weak["topic"],
                    language=weak["language"],
                    difficulty=weak["current_difficulty"],
                )
            return RecommendationOutput(
                recommended_activity="lesson",
                priority=3,
                reason="Start a new lesson",
            )
