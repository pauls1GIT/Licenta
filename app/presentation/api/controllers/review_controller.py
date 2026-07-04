from __future__ import annotations

from urllib import request

from fastapi import APIRouter, Depends

from app.application.use_cases.review_use_cases import ReviewUseCases
from app.presentation.api.composition_root import get_current_user, get_review_use_cases
from app.presentation.api.api_request_models import ReviewSubmitRequest

router = APIRouter(prefix="/review", tags=["review"])


@router.get("/due")
def review_due(language: str | None = None, user=Depends(get_current_user), use_cases: ReviewUseCases = Depends(get_review_use_cases)):
    return use_cases.due(user.id, language)


@router.post("/submit")
def review_submit(body: ReviewSubmitRequest, user=Depends(get_current_user), use_cases: ReviewUseCases = Depends(get_review_use_cases)):
    return use_cases.submit(user.id, body.items)

