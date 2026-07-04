from __future__ import annotations

from fastapi import APIRouter, Depends

from app.application.use_cases.analytics_use_cases import AnalyticsUseCases
from app.application.use_cases.learning_use_cases import LearningUseCases
from app.domain.domain_constants import ALLOWED_LANGUAGES
from app.presentation.api.composition_root import get_analytics_use_cases, get_current_user, get_learning_use_cases
from app.presentation.api.api_request_models import LearnRequest, LessonAnswerRequest, LessonRetryRequest, LessonStartRequest

router = APIRouter(tags=["learning"])


@router.get("/progress/me")
def progress_me(user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    return use_cases.progress(user.id, sorted(ALLOWED_LANGUAGES))


@router.get("/analytics/me")
def analytics_me(user=Depends(get_current_user), use_cases: AnalyticsUseCases = Depends(get_analytics_use_cases)):
    return use_cases.summary(user.id)


@router.get("/analytics/me/advanced")
def analytics_me_advanced(user=Depends(get_current_user), use_cases: AnalyticsUseCases = Depends(get_analytics_use_cases)):
    return use_cases.advanced(user.id)


@router.get("/recommendation/next")
def recommendation_next(user=Depends(get_current_user), use_cases: AnalyticsUseCases = Depends(get_analytics_use_cases)):
    return use_cases.recommendation_next(user.id)


@router.post("/learn")
def learn(body: LearnRequest, user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    if not body.lesson_id:
        return use_cases.start_legacy_lesson(user.id, body.language or "", body.category or "", body.scenario, body.difficulty or "medium")
    return use_cases.submit_legacy_lesson(user.id, body.lesson_id, body.answers or [])


@router.get("/learn/{lesson_id}")
def learn_get(lesson_id: str, user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    return use_cases.get_legacy_lesson(user.id, lesson_id)


@router.post("/learn/start")
def learn_start(body: LessonStartRequest, user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    return use_cases.start_step_lesson(user.id, body.language, body.category, body.scenario, body.difficulty)


@router.post("/learn/answer")
def learn_answer(body: LessonAnswerRequest, user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    return use_cases.answer_step_lesson(user.id, body.attempt_id, body.question_index, body.answer)


@router.post("/learn/retry")
def learn_retry(body: LessonRetryRequest, user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    return use_cases.retry_step_lesson(user.id, body.attempt_id)


@router.get("/learn/attempt/{attempt_id}")
def learn_attempt_get(attempt_id: str, user=Depends(get_current_user), use_cases: LearningUseCases = Depends(get_learning_use_cases)):
    return use_cases.get_step_attempt(user.id, attempt_id)

