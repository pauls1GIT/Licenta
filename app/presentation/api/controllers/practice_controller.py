from __future__ import annotations

from fastapi import APIRouter, Depends

from app.application.use_cases.language_practice_use_cases import LanguagePracticeUseCases
from app.presentation.api.composition_root import get_current_user, get_language_practice_use_cases
from app.presentation.api.api_request_models import (
    AdaptiveChallengeGenerateRequest,
    ChallengeGenerateRequest,
    ChallengeSubmitRequest,
    PracticeRequest,
    SentenceAnalyzeRequest,
    StoryMessageRequest,
    StoryStartRequest,
)
from app.application.contracts.practice_contracts import (
    ChallengeOutput,
    StoryMessageOutput,
    StoryStartOutput,
    SubmitChallengeOutput,
)

router = APIRouter(tags=["practice"])


@router.get("/leaderboard")
def leaderboard(user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.leaderboard()


@router.post("/practice")
def practice(body: PracticeRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.practice(body.language, body.topic)


@router.post("/challenge/generate", response_model=ChallengeOutput)
def challenge_generate(body: ChallengeGenerateRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.generate_challenge(user.id, body.language, body.topic, body.difficulty or "medium")


@router.post("/challenge/generate-adaptive", response_model=ChallengeOutput)
def challenge_generate_adaptive(body: AdaptiveChallengeGenerateRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.generate_adaptive_challenge(user.id, body.language, body.topic)


@router.post("/challenge/submit", response_model=SubmitChallengeOutput)
def challenge_submit(body: ChallengeSubmitRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.submit_challenge(user.id, body.challenge_id, body.answer)


@router.post("/story/start", response_model=StoryStartOutput)
def story_start(body: StoryStartRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.start_story(user.id, body.language)


@router.post("/story/message", response_model=StoryMessageOutput)
def story_message(body: StoryMessageRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.story_message(user.id, body.story_id, body.user_input)


@router.post("/sentence-analyzer")
def sentence_analyzer(body: SentenceAnalyzeRequest, user=Depends(get_current_user), use_cases: LanguagePracticeUseCases = Depends(get_language_practice_use_cases)):
    return use_cases.sentence_analyzer(body.language, body.text)

