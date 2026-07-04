from __future__ import annotations

from fastapi import APIRouter, Depends

from app.application.use_cases.profile_use_cases import ProfileUseCases
from app.presentation.api.composition_root import get_current_user, get_profile_use_cases
from app.presentation.api.api_request_models import DailyGoalRequest, FriendRequestCreate, FriendRequestRespond
from app.application.contracts.profile_contracts import ProfileOutput

router = APIRouter(tags=["profile"])


@router.get("/profile/me", response_model=ProfileOutput)
def profile_me(user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.profile(user)


@router.get("/profile/me/friends/requests")
def incoming_friend_requests(user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.incoming_friend_requests(user.id)


@router.post("/profile/me/friends/request")
def send_friend_request(body: FriendRequestCreate, user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.send_friend_request(user.id, body.username)


@router.post("/profile/me/friends/respond")
def respond_friend_request(body: FriendRequestRespond, user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.respond_friend_request(user, body.username, body.accept)


@router.get("/profile/me/xp-logs")
def xp_logs(user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.xp_logs(user.id)


@router.get("/goal")
def goal(user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.goal(user.id)


@router.put("/goal")
def update_goal(body: DailyGoalRequest, user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.update_goal(user.id, body.xp_goal, body.lessons_goal)


@router.post("/streak/recover")
def recover_streak(user=Depends(get_current_user), use_cases: ProfileUseCases = Depends(get_profile_use_cases)):
    return use_cases.recover_streak(user.id)

