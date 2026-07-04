from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# -- Input contracts ---------------------------------------------------------

@dataclass(frozen=True)
class UserIdentity:
    id: int
    username: str

@dataclass(frozen=True)
class SendFriendRequestInput:
    requester_id: int
    receiver_username: str

@dataclass(frozen=True)
class RespondFriendRequestInput:
    receiver_id: int
    receiver_username: str
    requester_username: str
    accept: bool

@dataclass(frozen=True)
class UpdateDailyGoalInput:
    user_id: int
    xp_goal: int
    lessons_goal: int

# -- Output contracts ---------------------------------------------------------

@dataclass(frozen=True)
class XpLogEntry:
    id: int
    source_type: str
    source_id: str | None
    base_xp: int
    bonus_xp: int
    multiplier: float
    final_xp: int
    streak_day: int
    metadata_json: str | None
    created_at: datetime


@dataclass(frozen=True)
class ProfileOutput:
    id: int
    username: str
    total_xp: int
    friends: list
    current_streak: int
    streak_freezes: int
    used_freezes: int
    recoveries_used: int
    level: int
    xp_into_level: int
    xp_for_next_level: int
    xp_breakdown: list


@dataclass(frozen=True)
class IncomingFriendRequestsOutput:
    incoming: list


@dataclass(frozen=True)
class OkOutput:
    ok: bool


@dataclass(frozen=True)
class XpLogsOutput:
    logs: list


@dataclass(frozen=True)
class GoalOutput:
    xp_goal: int
    lessons_goal: int
    xp_today: int
    lessons_today: int
    completed: bool


@dataclass(frozen=True)
class UpdateGoalOutput:
    xp_goal: int
    lessons_goal: int


@dataclass(frozen=True)
class RecoverStreakOutput:
    ok: bool
    current_streak: int

