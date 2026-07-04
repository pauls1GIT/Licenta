from __future__ import annotations

from app.domain.domain_events import ReviewCorrectEvent
from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.external_service_gateways import AnswerGrader
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.review_contracts import (
    DueReviewItem,
    DueReviewsOutput,
    ReviewResult,
    SubmitReviewOutput,
)


class ReviewUseCases:
    """Application interactors for spaced repetition review."""

    def __init__(self, uow: UnitOfWork, grader: AnswerGrader, event_bus: EventBus) -> None:
        self.uow = uow
        self.grader = grader
        self._event_bus = event_bus

    def due(self, user_id: int, language: str | None = None) -> DueReviewsOutput:
        with self.uow:
            items = self.uow.review.due_items(user_id, language=language, limit=10)
            return DueReviewsOutput(
                count=len(items),
                items=[
                    DueReviewItem(
                        review_id=item.id,
                        language=item.language,
                        topic=item.topic,
                        prompt=item.prompt,
                        next_review_at=item.next_review_at,
                    )
                    for item in items
                ],
            )

    def submit(self, user_id: int, items: list) -> SubmitReviewOutput:
        with self.uow:
            results: list[ReviewResult] = []
            xp_awarded = 0
            for submitted in items:
                item = self.uow.review.get_item(submitted.review_id, user_id)
                if not item:
                    results.append(ReviewResult(review_id=submitted.review_id, correct=False, topic="", detail="not found"))
                    continue
                ok = self.grader.check(submitted.answer, item.answer, "TRANSLATE")
                self.uow.review.update_schedule(item, ok)
                self.uow.mastery.record_result(user_id, item.language, item.topic, 1.0 if ok else 0.0)
                if ok:
                    xp_awarded += self._event_bus.publish(
                        ReviewCorrectEvent(
                            user_id=user_id,
                            review_id=item.id,
                            topic=item.topic,
                            language=item.language,
                        )
                    )
                results.append(ReviewResult(review_id=item.id, correct=ok, next_review_at=item.next_review_at, topic=item.topic))
            self.uow.commit()
            return SubmitReviewOutput(xp_awarded=xp_awarded, results=results)
