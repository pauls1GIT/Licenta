from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# -- Input contracts ---------------------------------------------------------

@dataclass(frozen=True)
class DueReviewsInput:
    user_id: int
    language: str | None = None

@dataclass(frozen=True)
class SubmitReviewsInput:
    user_id: int
    items: list

# -- Output contracts ---------------------------------------------------------

@dataclass(frozen=True)
class DueReviewItem:
    review_id: str
    language: str
    topic: str
    prompt: str
    next_review_at: datetime | None


@dataclass(frozen=True)
class DueReviewsOutput:
    count: int
    items: list  # list[DueReviewItem]


@dataclass(frozen=True)
class ReviewResult:
    review_id: str
    correct: bool
    topic: str
    next_review_at: datetime | None = None
    detail: str | None = None  # present when item was not found


@dataclass(frozen=True)
class SubmitReviewOutput:
    xp_awarded: int
    results: list  # list[ReviewResult]
