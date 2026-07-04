from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from app.application.use_cases.speaking_use_cases import SpeakingUseCases
from app.presentation.api.composition_root import get_current_user, get_speaking_use_cases
from app.presentation.api.api_request_models import SpeakingRealtimeEndRequest, SpeakingRealtimeStartRequest, SpeakingTurnLogRequest

router = APIRouter(prefix="/speaking/realtime", tags=["speaking"])


@router.post("/start")
def speaking_realtime_start(body: SpeakingRealtimeStartRequest, user=Depends(get_current_user), use_cases: SpeakingUseCases = Depends(get_speaking_use_cases)):
    return use_cases.start(user.id, body.language, body.scenario, body.difficulty, body.voice)


@router.post("/sdp/{session_id}")
async def speaking_realtime_sdp(session_id: str, request: Request, voice: str = "marin", user=Depends(get_current_user), use_cases: SpeakingUseCases = Depends(get_speaking_use_cases)):
    browser_sdp = (await request.body()).decode("utf-8")
    answer_sdp = use_cases.connect_sdp(user.id, session_id, browser_sdp, voice)
    return Response(content=answer_sdp, media_type="application/sdp")


@router.post("/turn")
def speaking_realtime_turn(body: SpeakingTurnLogRequest, user=Depends(get_current_user), use_cases: SpeakingUseCases = Depends(get_speaking_use_cases)):
    return use_cases.log_turn(user.id, body.session_id, body.role, body.transcript, body.evaluation)


@router.get("/session/{session_id}")
def speaking_realtime_get(session_id: str, user=Depends(get_current_user), use_cases: SpeakingUseCases = Depends(get_speaking_use_cases)):
    return use_cases.get_session(user.id, session_id)


@router.post("/end")
def speaking_realtime_end(body: SpeakingRealtimeEndRequest, user=Depends(get_current_user), use_cases: SpeakingUseCases = Depends(get_speaking_use_cases)):
    return use_cases.end(user.id, body.session_id)

