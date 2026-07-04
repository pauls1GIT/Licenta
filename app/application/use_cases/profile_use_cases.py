from __future__ import annotations

from app.domain.domain_errors import AppError
from app.domain.domain_events import FriendAcceptedEvent
from app.domain.domain_policies import level_from_xp
from app.application.interfaces.event_bus_interface import EventBus
from app.application.interfaces.unit_of_work_interface import UnitOfWork
from app.application.contracts.profile_contracts import (
    GoalOutput,
    IncomingFriendRequestsOutput,
    OkOutput,
    ProfileOutput,
    RecoverStreakOutput,
    UpdateGoalOutput,
    XpLogEntry,
    XpLogsOutput,
)


class ProfileUseCases:
    """Application interactors for profile, friends, streaks, goals, and XP."""

    def __init__(self, uow: UnitOfWork, event_bus: EventBus) -> None:
        self.uow = uow
        self._event_bus = event_bus

    def profile(self, user) -> ProfileOutput:
        with self.uow:
            total = self.uow.xp.total_xp(user.id)
            level = level_from_xp(total)
            streak = self.uow.xp.get_or_create_streak(user.id)
            friends = self.uow.social.friends_usernames(user.id)
            breakdown = self.uow.xp.breakdown(user.id)
            self.uow.commit()
            return ProfileOutput(
                id=user.id,
                username=user.username,
                total_xp=total,
                friends=friends,
                current_streak=int(streak.current_streak),
                streak_freezes=int(streak.freeze_tokens),
                used_freezes=int(streak.used_freezes),
                recoveries_used=int(streak.recoveries_used),
                level=level["level"],
                xp_into_level=level["xp_into_level"],
                xp_for_next_level=level["xp_for_next_level"],
                xp_breakdown=breakdown,
            )

    def incoming_friend_requests(self, user_id: int) -> IncomingFriendRequestsOutput:
        with self.uow:
            return IncomingFriendRequestsOutput(incoming=self.uow.social.incoming_requests(user_id))

    def send_friend_request(self, requester_id: int, receiver_username: str) -> OkOutput:
        with self.uow:
            result = self.uow.social.send_request(requester_id, receiver_username)
            if not result["ok"]:
                raise AppError("FRIEND_REQUEST_FAILED", result["detail"], 400)
            self.uow.commit()
            return OkOutput(ok=True)

    def respond_friend_request(self, receiver, requester_username: str, accept: bool) -> OkOutput:
        with self.uow:
            result = self.uow.social.respond_request(receiver.id, requester_username, accept)
            if not result["ok"]:
                raise AppError("FRIEND_REQUEST_FAILED", result["detail"], 400)
            if accept:
                requester_id = result.get("friend_id")
                if requester_id:
                    self._event_bus.publish(
                        FriendAcceptedEvent(
                            user_id=receiver.id,
                            friend_id=requester_id,
                            friend_username=requester_username,
                        )
                    )
                    self._event_bus.publish(
                        FriendAcceptedEvent(
                            user_id=requester_id,
                            friend_id=receiver.id,
                            friend_username=receiver.username,
                        )
                    )
            self.uow.commit()
            return OkOutput(ok=True)

    def xp_logs(self, user_id: int) -> XpLogsOutput:
        with self.uow:
            rows = self.uow.xp.logs(user_id)
            return XpLogsOutput(
                logs=[
                    XpLogEntry(
                        id=row.id,
                        source_type=row.source_type,
                        source_id=row.source_id,
                        base_xp=row.base_xp,
                        bonus_xp=row.bonus_xp,
                        multiplier=row.multiplier,
                        final_xp=row.final_xp,
                        streak_day=row.streak_day,
                        metadata_json=row.metadata_json,
                        created_at=row.created_at,
                    )
                    for row in rows
                ]
            )

    def goal(self, user_id: int) -> GoalOutput:
        with self.uow:
            goal = self.uow.goals.get_or_create(user_id)
            xp_today = self.uow.goals.xp_today(user_id)
            lessons_today = self.uow.goals.lessons_completed_today(user_id)
            self.uow.commit()
            return GoalOutput(
                xp_goal=goal.xp_goal,
                lessons_goal=goal.lessons_goal,
                xp_today=xp_today,
                lessons_today=lessons_today,
                completed=xp_today >= goal.xp_goal and lessons_today >= goal.lessons_goal,
            )

    def update_goal(self, user_id: int, xp_goal: int, lessons_goal: int) -> UpdateGoalOutput:
        with self.uow:
            goal = self.uow.goals.set_goal(user_id, xp_goal, lessons_goal)
            self.uow.commit()
            return UpdateGoalOutput(xp_goal=goal.xp_goal, lessons_goal=goal.lessons_goal)

    def recover_streak(self, user_id: int) -> RecoverStreakOutput:
        with self.uow:
            result = self.uow.xp.recover_streak(user_id)
            if not result["ok"]:
                raise AppError("STREAK_RECOVERY_FAILED", result["detail"], 400)
            self.uow.commit()
            return RecoverStreakOutput(ok=True, current_streak=result["current_streak"])
