from __future__ import annotations

import json
import random
import string
from datetime import date, datetime, timedelta

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.domain.domain_constants import GENERAL_NOTION_THEMES, MASTERY_ALPHA, SCENARIO_THEMES
from app.domain.domain_policies import difficulty_from_mastery, streak_multiplier, xp_for
from app.infrastructure.db import sqlalchemy_models as models


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int):
        return self.db.query(models.User).filter(models.User.id == user_id).first()

    def get_by_username(self, username: str):
        return self.db.query(models.User).filter(models.User.username == username).first()

    def create(self, username: str, password_hash: str):
        user = models.User(username=username, password_hash=password_hash)
        self.db.add(user)
        self.db.flush()
        return user


class SocialRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def friends_usernames(self, user_id: int) -> list[str]:
        rows = self.db.query(models.Friend).filter(
            or_(models.Friend.requester_id == user_id, models.Friend.receiver_id == user_id),
            models.Friend.status == "ACCEPTED",
        ).all()
        other_ids = [row.receiver_id if row.requester_id == user_id else row.requester_id for row in rows]
        if not other_ids:
            return []
        users = self.db.query(models.User).filter(models.User.id.in_(other_ids)).all()
        return [user.username for user in users]

    def incoming_requests(self, user_id: int) -> list[str]:
        rows = self.db.query(models.Friend).filter(
            models.Friend.receiver_id == user_id,
            models.Friend.status == "PENDING",
        ).all()
        if not rows:
            return []
        requester_ids = [row.requester_id for row in rows]
        users = self.db.query(models.User).filter(models.User.id.in_(requester_ids)).all()
        return [user.username for user in users]

    def send_request(self, requester_id: int, receiver_username: str) -> dict:
        receiver = self.db.query(models.User).filter(models.User.username == receiver_username).first()
        if not receiver:
            return {"ok": False, "detail": "User not found"}
        if receiver.id == requester_id:
            return {"ok": False, "detail": "Cannot friend self"}
        existing = self.db.query(models.Friend).filter(
            or_(
                and_(models.Friend.requester_id == requester_id, models.Friend.receiver_id == receiver.id),
                and_(models.Friend.requester_id == receiver.id, models.Friend.receiver_id == requester_id),
            )
        ).first()
        if existing:
            if existing.status == "PENDING":
                return {"ok": False, "detail": "Request already pending"}
            if existing.status == "ACCEPTED":
                return {"ok": False, "detail": "Already friends"}
            return {"ok": False, "detail": "Request exists"}
        self.db.add(models.Friend(requester_id=requester_id, receiver_id=receiver.id, status="PENDING"))
        return {"ok": True}

    def respond_request(self, receiver_id: int, requester_username: str, accept: bool) -> dict:
        requester = self.db.query(models.User).filter(models.User.username == requester_username).first()
        if not requester:
            return {"ok": False, "detail": "User not found"}
        friend_request = self.db.query(models.Friend).filter(
            models.Friend.requester_id == requester.id,
            models.Friend.receiver_id == receiver_id,
            models.Friend.status == "PENDING",
        ).first()
        if not friend_request:
            return {"ok": False, "detail": "Request not found"}
        if not accept:
            self.db.delete(friend_request)
            return {"ok": True, "friend_id": requester.id}
        friend_request.status = "ACCEPTED"
        reverse = self.db.query(models.Friend).filter(
            models.Friend.requester_id == receiver_id,
            models.Friend.receiver_id == requester.id,
        ).first()
        if not reverse:
            self.db.add(models.Friend(requester_id=receiver_id, receiver_id=requester.id, status="ACCEPTED"))
        return {"ok": True, "friend_id": requester.id}


class XpRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def total_xp(self, user_id: int) -> int:
        value = self.db.query(func.coalesce(func.sum(models.XPLog.final_xp), 0)).filter(
            models.XPLog.user_id == user_id
        ).scalar()
        return int(value or 0)

    def logs(self, user_id: int, limit: int = 50):
        return self.db.query(models.XPLog).filter(models.XPLog.user_id == user_id).order_by(
            models.XPLog.created_at.desc()
        ).limit(limit).all()

    def breakdown(self, user_id: int) -> list[dict]:
        rows = self.db.query(models.XPLog.source_type, func.sum(models.XPLog.final_xp).label("xp")).filter(
            models.XPLog.user_id == user_id
        ).group_by(models.XPLog.source_type).all()
        return [{"source_type": row.source_type, "xp": int(row.xp)} for row in rows]

    def leaderboard_30_days(self) -> list[dict]:
        cutoff = datetime.utcnow() - timedelta(days=30)
        rows = (
            self.db.query(models.XPLog.user_id, func.sum(models.XPLog.final_xp).label("xp"))
            .filter(models.XPLog.created_at >= cutoff)
            .group_by(models.XPLog.user_id)
            .order_by(func.sum(models.XPLog.final_xp).desc())
            .all()
        )
        if not rows:
            return []
        user_ids = [row.user_id for row in rows]
        names = {user.id: user.username for user in self.db.query(models.User).filter(models.User.id.in_(user_ids)).all()}
        return [{"user_id": row.user_id, "username": names.get(row.user_id, ""), "xp": int(row.xp)} for row in rows]

    def get_or_create_streak(self, user_id: int):
        row = self.db.query(models.UserStreak).filter(models.UserStreak.user_id == user_id).first()
        if not row:
            row = models.UserStreak(
                user_id=user_id,
                current_streak=0,
                last_activity_date=None,
                freeze_tokens=1,
                used_freezes=0,
                recoveries_used=0,
            )
            self.db.add(row)
            self.db.flush()
        return row

    def update_streak(self, user_id: int) -> int:
        row = self.get_or_create_streak(user_id)
        today = date.today()
        last = row.last_activity_date
        if last == today:
            return int(row.current_streak)
        if last == today - timedelta(days=1):
            row.current_streak += 1
        elif last == today - timedelta(days=2) and row.freeze_tokens > 0:
            row.freeze_tokens -= 1
            row.used_freezes += 1
        else:
            row.current_streak = 1
        row.last_activity_date = today
        return int(row.current_streak)

    def recover_streak(self, user_id: int) -> dict:
        row = self.get_or_create_streak(user_id)
        today = date.today()
        if row.last_activity_date == today:
            return {"ok": False, "detail": "Streak already active today"}
        if row.last_activity_date not in {today - timedelta(days=1), today - timedelta(days=2)}:
            return {"ok": False, "detail": "Recovery window expired"}
        row.current_streak = max(1, int(row.current_streak))
        row.last_activity_date = today
        row.recoveries_used += 1
        return {"ok": True, "current_streak": int(row.current_streak)}

    def award(self, user_id: int, source_type: str, source_id: str | None = None, bonus_xp: int = 0, metadata: dict | None = None):
        base_xp = xp_for(source_type)
        streak_day = self.update_streak(user_id)
        multiplier = streak_multiplier(streak_day)
        final_xp = int(round((base_xp + int(bonus_xp)) * multiplier))
        log = models.XPLog(
            user_id=user_id,
            source_type=source_type,
            reason=source_type,
            source_id=source_id,
            base_xp=base_xp,
            bonus_xp=int(bonus_xp),
            multiplier=multiplier,
            final_xp=final_xp,
            streak_day=streak_day,
            metadata_json=json.dumps(metadata or {}),
        )
        self.db.add(log)
        self.db.flush()
        return log


class GoalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_or_create(self, user_id: int):
        row = self.db.query(models.DailyGoal).filter(models.DailyGoal.user_id == user_id).first()
        if not row:
            row = models.DailyGoal(user_id=user_id, xp_goal=50, lessons_goal=1)
            self.db.add(row)
            self.db.flush()
        return row

    def set_goal(self, user_id: int, xp_goal: int, lessons_goal: int):
        row = self.get_or_create(user_id)
        row.xp_goal = int(xp_goal)
        row.lessons_goal = int(lessons_goal)
        return row

    def xp_today(self, user_id: int) -> int:
        today = date.today()
        rows = self.db.query(models.XPLog.final_xp, models.XPLog.created_at).filter(models.XPLog.user_id == user_id).all()
        return int(sum(int(row.final_xp) for row in rows if row.created_at.date() == today))

    def lessons_completed_today(self, user_id: int) -> int:
        today = date.today()
        rows = self.db.query(models.LearnSession.completed_at).filter(
            models.LearnSession.user_id == user_id,
            models.LearnSession.passed == True,  # noqa: E712
            models.LearnSession.completed_at.is_not(None),
        ).all()
        return sum(1 for row in rows if row.completed_at.date() == today)


class MasteryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_or_create(self, user_id: int, language: str, topic: str):
        lang = language.lower()
        top = (topic or "general").lower()
        row = self.db.query(models.UserTopicMastery).filter(
            models.UserTopicMastery.user_id == user_id,
            models.UserTopicMastery.language == lang,
            models.UserTopicMastery.topic == top,
        ).first()
        if not row:
            row = models.UserTopicMastery(
                user_id=user_id,
                language=lang,
                topic=top,
                mastery=0.50,
                attempts=0,
                correct=0,
                wrong=0,
                current_difficulty="easy",
            )
            self.db.add(row)
            self.db.flush()
        return row

    def record_result(self, user_id: int, language: str, topic: str, score: float):
        row = self.get_or_create(user_id, language, topic)
        bounded = max(0.0, min(1.0, float(score)))
        row.mastery = float(row.mastery) + MASTERY_ALPHA * (bounded - float(row.mastery))
        row.attempts += 1
        if bounded >= 0.70:
            row.correct += 1
        else:
            row.wrong += 1
        row.current_difficulty = difficulty_from_mastery(row.mastery)
        self.db.flush()
        return row

    def weakest(self, user_id: int, language: str | None = None) -> dict | None:
        q = self.db.query(models.UserTopicMastery).filter(models.UserTopicMastery.user_id == user_id)
        if language:
            q = q.filter(models.UserTopicMastery.language == language.lower())
        rows = q.all()
        if not rows:
            return None
        row = sorted(rows, key=lambda x: (float(x.mastery), -int(x.attempts)))[0]
        return {
            "language": row.language,
            "topic": row.topic,
            "mastery": round(float(row.mastery), 3),
            "attempts": int(row.attempts),
            "current_difficulty": row.current_difficulty,
        }

    def strongest(self, user_id: int, limit: int = 5) -> list[dict]:
        rows = self.db.query(models.UserTopicMastery).filter(models.UserTopicMastery.user_id == user_id).all()
        rows = sorted(rows, key=lambda x: (-float(x.mastery), -int(x.attempts)))[:limit]
        return [
            {"language": row.language, "topic": row.topic, "mastery": round(float(row.mastery), 3), "attempts": int(row.attempts)}
            for row in rows
        ]

    def overview(self, user_id: int) -> list[dict]:
        rows = self.db.query(models.UserTopicMastery).filter(models.UserTopicMastery.user_id == user_id).all()
        return [
            {
                "language": row.language,
                "topic": row.topic,
                "mastery": round(float(row.mastery), 3),
                "attempts": int(row.attempts),
                "correct": int(row.correct),
                "wrong": int(row.wrong),
                "current_difficulty": row.current_difficulty,
            }
            for row in rows
        ]

    def adaptive_difficulty(self, user_id: int, language: str, topic: str | None = None) -> str:
        if topic:
            return self.get_or_create(user_id, language, topic).current_difficulty
        weak = self.weakest(user_id, language)
        return weak["current_difficulty"] if weak else "easy"


class ReviewRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_item(self, user_id: int, language: str, topic: str, source_type: str, source_id: str, prompt: str, answer: str):
        existing = self.db.query(models.ReviewItem).filter(
            models.ReviewItem.user_id == user_id,
            models.ReviewItem.source_type == source_type,
            models.ReviewItem.source_id == source_id,
            models.ReviewItem.prompt == prompt,
        ).first()
        if existing:
            return existing
        item = models.ReviewItem(
            user_id=user_id,
            language=language.lower(),
            topic=(topic or "general").lower(),
            source_type=source_type,
            source_id=source_id,
            prompt=prompt,
            answer=answer,
        )
        self.db.add(item)
        self.db.flush()
        return item

    def due_items(self, user_id: int, language: str | None = None, limit: int = 10):
        now = datetime.utcnow()
        q = self.db.query(models.ReviewItem).filter(models.ReviewItem.user_id == user_id, models.ReviewItem.next_review_at <= now)
        if language:
            q = q.filter(models.ReviewItem.language == language.lower())
        return q.order_by(models.ReviewItem.next_review_at.asc()).limit(limit).all()

    def get_item(self, review_id: str, user_id: int):
        return self.db.query(models.ReviewItem).filter(models.ReviewItem.id == review_id, models.ReviewItem.user_id == user_id).first()

    def update_schedule(self, item: models.ReviewItem, is_correct: bool):
        if is_correct:
            item.repetitions += 1
            if item.repetitions == 1:
                item.interval_days = 1
            elif item.repetitions == 2:
                item.interval_days = 3
            else:
                item.interval_days = max(1, int(round(item.interval_days * item.ease_factor)))
            item.ease_factor = min(3.0, float(item.ease_factor) + 0.1)
        else:
            item.repetitions = 0
            item.interval_days = 1
            item.ease_factor = max(1.3, float(item.ease_factor) - 0.2)
        item.last_result = bool(is_correct)
        item.next_review_at = datetime.utcnow() + timedelta(days=int(item.interval_days))
        return item


class LessonRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_next_lesson_order(self, user_id: int, language: str) -> int:
        done = self.db.query(models.UserLessonProgress).filter(
            models.UserLessonProgress.user_id == user_id,
            models.UserLessonProgress.language == language.lower(),
            models.UserLessonProgress.completed == True,  # noqa: E712
        ).count()
        return done + 1

    def mark_completed(self, user_id: int, language: str, order: int, lesson_id: str | None = None) -> None:
        existing = self.db.query(models.UserLessonProgress).filter(
            models.UserLessonProgress.user_id == user_id,
            models.UserLessonProgress.language == language.lower(),
            models.UserLessonProgress.lesson_order == order,
        ).first()
        if existing:
            existing.completed = True
            existing.lesson_id = lesson_id
        else:
            self.db.add(models.UserLessonProgress(
                user_id=user_id,
                language=language.lower(),
                lesson_order=order,
                lesson_id=lesson_id,
                completed=True,
            ))

    def choose_theme(self, user_id: int, language: str, category: str, scenario: str | None):
        category = category.upper()
        pool = GENERAL_NOTION_THEMES if category == "GENERAL_NOTIONS" else SCENARIO_THEMES.get(
            (scenario or "").lower(),
            ["basic_interaction", "asking_information", "making_request", "solving_problem", "closing_interaction"],
        )
        recent_rows = self.db.query(models.LearnThemeHistory.theme).filter(
            models.LearnThemeHistory.user_id == user_id,
            models.LearnThemeHistory.language == language.lower(),
            models.LearnThemeHistory.category == category,
            models.LearnThemeHistory.scenario == (scenario.lower() if scenario else None),
        ).order_by(models.LearnThemeHistory.created_at.desc()).limit(len(pool)).all()
        recent = [row.theme for row in recent_rows]
        for theme in pool:
            if theme not in recent:
                return theme
        return pool[0]

    def record_theme(self, user_id: int, language: str, category: str, scenario: str | None, theme: str) -> None:
        self.db.add(models.LearnThemeHistory(
            user_id=user_id,
            language=language.lower(),
            category=category.upper(),
            scenario=scenario.lower() if scenario else None,
            theme=theme,
        ))

    def create_legacy_session(self, user_id: int, language: str, category: str, scenario: str | None, payload_json: str, difficulty: str, topic_focus: str | None):
        lesson_order = self.get_next_lesson_order(user_id, language)
        row = models.LearnSession(
            user_id=user_id,
            language=language.lower(),
            category=category,
            scenario=scenario,
            difficulty=difficulty.lower(),
            topic_focus=topic_focus,
            lesson_order=lesson_order,
            payload=payload_json,
            attempts=0,
            passed=False,
            xp_awarded=False,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_legacy_session(self, lesson_id: str):
        return self.db.query(models.LearnSession).filter(models.LearnSession.id == lesson_id).first()

    def bump_legacy_attempt(self, session):
        session.attempts += 1

    def mark_legacy_passed(self, session):
        session.passed = True
        if session.completed_at is None:
            now = datetime.utcnow()
            session.completed_at = now
            created = session.created_at.replace(tzinfo=None) if getattr(session.created_at, "tzinfo", None) else session.created_at
            session.duration_seconds = max(0, int((now - created).total_seconds()))

    def mark_legacy_xp_awarded(self, session):
        session.xp_awarded = True

    def _questions_from_template(self, template) -> list[dict]:
        try:
            return json.loads(template.questions_json or "[]")
        except json.JSONDecodeError:
            return []

    def _explanations_from_template(self, template) -> dict:
        try:
            return json.loads(template.explanations_json or "{}")
        except json.JSONDecodeError:
            return {"grammar_notes": [], "vocabulary": [], "patterns": []}

    def _public_question(self, question: dict, index: int) -> dict:
        item = dict(question or {})
        item.pop("answer", None)
        item["q_index"] = index
        return item

    def create_template_from_payload(self, language: str, category: str, scenario: str | None, difficulty: str, theme: str, payload_json: str):
        data = json.loads(payload_json)
        template = models.LessonTemplate(
            language=language.lower(),
            category=category.upper(),
            scenario=scenario.lower() if scenario else None,
            theme=(theme or data.get("topic_focus") or "general").lower(),
            difficulty=difficulty.lower(),
            text_target=str(data.get("text_target", "")),
            translation_en=str(data.get("translation_en", "")),
            explanations_json=json.dumps(data.get("explanations", {"grammar_notes": [], "vocabulary": [], "patterns": []}), ensure_ascii=False),
            questions_json=json.dumps(data.get("questions", []), ensure_ascii=False),
        )
        self.db.add(template)
        self.db.flush()
        return template

    def create_attempt(self, user_id: int, template_id: str):
        template = self.get_template(template_id)
        questions = self._questions_from_template(template) if template else []
        attempt = models.LessonAttempt(
            user_id=user_id,
            lesson_template_id=template_id,
            status="STARTED",
            current_index=0,
            correct_count=0,
            total_questions=len(questions) or 10,
            attempt_number=1,
            score=0,
            passed=False,
            xp_awarded=False,
            xp_amount=0,
        )
        self.db.add(attempt)
        self.db.flush()
        return attempt

    def get_attempt(self, attempt_id: str, user_id: int | None = None):
        q = self.db.query(models.LessonAttempt).filter(models.LessonAttempt.id == attempt_id)
        if user_id is not None:
            q = q.filter(models.LessonAttempt.user_id == user_id)
        return q.first()

    def get_template(self, template_id: str):
        return self.db.query(models.LessonTemplate).filter(models.LessonTemplate.id == template_id).first()

    def serialize_attempt(self, attempt, include_first_question: bool = True) -> dict | None:
        template = self.get_template(attempt.lesson_template_id)
        if not template:
            return None
        questions = self._questions_from_template(template)
        next_q = None
        if include_first_question and 0 <= attempt.current_index < len(questions) and attempt.status not in {"PASSED", "FAILED", "ABANDONED"}:
            next_q = self._public_question(questions[attempt.current_index], attempt.current_index)
        return {
            "attempt_id": attempt.id,
            "template_id": template.id,
            "status": attempt.status,
            "current_index": attempt.current_index,
            "correct_count": attempt.correct_count,
            "total_questions": attempt.total_questions,
            "attempt_number": attempt.attempt_number,
            "passed": attempt.passed,
            "xp_awarded": attempt.xp_amount,
            "lesson": {
                "language": template.language,
                "category": template.category,
                "scenario": template.scenario,
                "theme": template.theme,
                "difficulty": template.difficulty,
                "text_target": template.text_target,
                "translation_en": template.translation_en,
                "explanations": self._explanations_from_template(template),
            },
            "next_question": next_q,
        }

    def get_answer(self, attempt_id: str, question_index: int):
        return self.db.query(models.LessonAnswer).filter(
            models.LessonAnswer.attempt_id == attempt_id,
            models.LessonAnswer.question_index == question_index,
        ).first()

    def save_answer(self, attempt, question_index: int, question: dict, user_answer: str, correct_answer: str, is_correct: bool):
        row = models.LessonAnswer(
            attempt_id=attempt.id,
            question_index=question_index,
            question_type=(question.get("type") or "FREE_TEXT"),
            question_text=question.get("question", ""),
            user_answer=user_answer,
            correct_answer=correct_answer,
            is_correct=is_correct,
            feedback=question.get("explanation", ""),
        )
        self.db.add(row)
        if is_correct:
            attempt.correct_count += 1
        attempt.current_index = max(attempt.current_index, question_index + 1)
        attempt.status = "IN_PROGRESS"
        self.db.flush()
        return row

    def finalize_attempt(self, attempt):
        attempt.score = int(attempt.correct_count)
        attempt.passed = attempt.score >= 7
        attempt.status = "PASSED" if attempt.passed else "FAILED"
        attempt.submitted_at = datetime.utcnow()
        self.db.flush()
        return attempt

    def reset_attempt(self, attempt):
        self.db.query(models.LessonAnswer).filter(models.LessonAnswer.attempt_id == attempt.id).delete()
        attempt.status = "STARTED"
        attempt.current_index = 0
        attempt.correct_count = 0
        attempt.score = 0
        attempt.passed = False
        attempt.attempt_number += 1
        attempt.submitted_at = None
        self.db.flush()
        return attempt

    def mark_attempt_xp_awarded(self, attempt_id: str, xp_amount: int) -> None:
        attempt = self.db.query(models.LessonAttempt).filter(models.LessonAttempt.id == attempt_id).first()
        if attempt:
            attempt.xp_awarded = True
            attempt.xp_amount = xp_amount


class ChallengeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user_id: int, language: str, topic: str, question_type: str, prompt: str, answer: str, difficulty: str = "medium") -> str:
        row = models.ChallengeSession(
            user_id=user_id,
            language=language.lower(),
            topic=topic.lower(),
            difficulty=difficulty.lower(),
            q_type=question_type,
            prompt=prompt,
            answer=answer,
        )
        self.db.add(row)
        self.db.flush()
        return row.id

    def get(self, challenge_id: str):
        return self.db.query(models.ChallengeSession).filter(models.ChallengeSession.id == challenge_id).first()

    def finalize(self, challenge):
        if challenge.completed_at is None:
            now = datetime.utcnow()
            challenge.completed_at = now
            created = challenge.created_at.replace(tzinfo=None) if getattr(challenge.created_at, "tzinfo", None) else challenge.created_at
            challenge.duration_seconds = max(0, int((now - created).total_seconds()))

    def mark_awarded(self, challenge):
        challenge.awarded = True


class StoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user_id: int, language: str, assistant_first: str) -> str:
        row = models.StorySession(user_id=user_id, language=language, history=f"Assistant: {assistant_first}")
        self.db.add(row)
        self.db.flush()
        return row.id

    def get(self, story_id: str):
        return self.db.query(models.StorySession).filter(models.StorySession.id == story_id).first()

    def append(self, story, user_input: str, assistant: str) -> None:
        story.history = f"{story.history}\nUser: {user_input}\nAssistant: {assistant}"


class AnalyticsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def summary(self, user_id: int) -> dict:
        lesson_rows = self.db.query(models.LearnSession.duration_seconds).filter(
            models.LearnSession.user_id == user_id,
            models.LearnSession.duration_seconds.is_not(None),
        ).all()
        challenge_rows = self.db.query(models.ChallengeSession.duration_seconds).filter(
            models.ChallengeSession.user_id == user_id,
            models.ChallengeSession.duration_seconds.is_not(None),
        ).all()
        lesson_times = [int(row.duration_seconds) for row in lesson_rows if row.duration_seconds is not None]
        challenge_times = [int(row.duration_seconds) for row in challenge_rows if row.duration_seconds is not None]
        active_rows = self.db.query(models.XPLog.created_at).filter(
            models.XPLog.user_id == user_id,
            models.XPLog.created_at >= datetime.utcnow() - timedelta(days=30),
        ).all()
        active_days = len({row.created_at.date().isoformat() for row in active_rows})
        return {
            "completed_lessons": self.db.query(models.LearnSession).filter(
                models.LearnSession.user_id == user_id,
                models.LearnSession.passed == True,  # noqa: E712
            ).count(),
            "completed_challenges": self.db.query(models.ChallengeSession).filter(
                models.ChallengeSession.user_id == user_id,
                models.ChallengeSession.completed_at.is_not(None),
            ).count(),
            "avg_lesson_seconds": int(sum(lesson_times) / len(lesson_times)) if lesson_times else 0,
            "avg_challenge_seconds": int(sum(challenge_times) / len(challenge_times)) if challenge_times else 0,
            "active_days_last_30": active_days,
        }

    def advanced(self, user_id: int, mastery_repo: "MasteryRepository", xp_repo: "XpRepository") -> dict:
        # Deprecated: compose analytics in AnalyticsUseCases instead of here.
        return {
            "summary": self.summary(user_id),
            "xp_breakdown": xp_repo.breakdown(user_id),
            "mastery": mastery_repo.overview(user_id),
            "strongest_topics": mastery_repo.strongest(user_id),
            "weakest_topic": mastery_repo.weakest(user_id),
        }


class SpeakingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_session(self, user_id: int, language: str, scenario: str, difficulty: str, instructions: str):
        row = models.SpeakingSession(
            user_id=user_id,
            language=language.lower(),
            scenario=scenario.lower(),
            difficulty=difficulty.lower(),
            status="ACTIVE",
            instructions=instructions,
            total_turns=0,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_session(self, session_id: str, user_id: int | None = None):
        q = self.db.query(models.SpeakingSession).filter(models.SpeakingSession.id == session_id)
        if user_id is not None:
            q = q.filter(models.SpeakingSession.user_id == user_id)
        return q.first()

    def end_session(self, session):
        session.status = "ENDED"
        session.ended_at = datetime.utcnow()
        return session

    def save_turn(self, session, role: str, transcript: str, evaluation: dict | None = None):
        count = self.db.query(models.SpeakingTurn).filter(models.SpeakingTurn.session_id == session.id).count()
        turn = models.SpeakingTurn(
            session_id=session.id,
            turn_index=count,
            role=role[:20],
            transcript=transcript,
            evaluation_json=json.dumps(evaluation or {}),
            language_score=(evaluation or {}).get("language_score"),
            meaning_score=(evaluation or {}).get("meaning_score"),
            grammar_score=(evaluation or {}).get("grammar_score"),
        )
        self.db.add(turn)
        session.total_turns = count + 1
        self.db.flush()
        return turn

    def turns_for_session(self, session_id: str):
        return self.db.query(models.SpeakingTurn).filter(
            models.SpeakingTurn.session_id == session_id
        ).order_by(models.SpeakingTurn.turn_index.asc()).all()


class BattleRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def generate_code(self, length: int = 6) -> str:
        chars = string.ascii_uppercase + string.digits
        for _ in range(20):
            code = "".join(random.choices(chars, k=length))
            exists = self.db.query(models.BattleLobby).filter(models.BattleLobby.code == code).first()
            if not exists:
                return code
        raise RuntimeError("Could not generate unique lobby code")

    def create_lobby(self, host_id: int, language: str, topic: str, difficulty: str, num_questions: int, max_players: int):
        row = models.BattleLobby(
            code=self.generate_code(),
            host_id=host_id,
            language=language.lower(),
            topic=topic.lower(),
            difficulty=difficulty.lower(),
            num_questions=num_questions,
            max_players=max_players,
            status="WAITING",
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_lobby_by_code(self, code: str):
        return self.db.query(models.BattleLobby).filter(models.BattleLobby.code == code.upper()).first()

    def get_lobby(self, lobby_id: str):
        return self.db.query(models.BattleLobby).filter(models.BattleLobby.id == lobby_id).first()

    def create_session(self, lobby_id: str, player_ids: list[int], questions: list[dict]):
        row = models.BattleSession(
            lobby_id=lobby_id,
            players_json=json.dumps(player_ids),
            questions_json=json.dumps(questions),
        )
        self.db.add(row)
        self.db.flush()
        return row

    def finish_session(self, session_id: str, scores: dict[int, int], winner_id: int | None):
        row = self.db.query(models.BattleSession).filter(models.BattleSession.id == session_id).first()
        if row:
            row.scores_json = json.dumps({str(k): int(v) for k, v in scores.items()})
            row.winner_id = winner_id
            row.ended_at = datetime.utcnow()
        return row

    def update_lobby_status(self, lobby_id: str, status: str) -> None:
        row = self.get_lobby(lobby_id)
        if row:
            row.status = status


class RequestLogRepository:
    """SQLAlchemy implementation of the RequestLogRepository port."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(
        self,
        *,
        method: str,
        path: str,
        query_params: str | None,
        request_body: str | None,
        status_code: int | None,
        process_time_ms: float | None,
        client_ip: str | None,
        user_agent: str | None,
        user_id: int | None,
        error_detail: str | None,
    ) -> None:
        entry = models.RequestLog(
            method=method,
            path=path,
            query_params=query_params,
            request_body=request_body,
            status_code=status_code,
            process_time_ms=process_time_ms,
            client_ip=client_ip,
            user_agent=(user_agent or "")[:255],
            user_id=user_id,
            error_detail=error_detail,
        )
        self.db.add(entry)
        # NOTE: The caller (UoW) is responsible for committing.

