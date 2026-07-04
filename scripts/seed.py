"""
Seed script — populates the database with demo data.

Usage (from the project root):
    python scripts/seed.py

It is idempotent: running it twice will not create duplicate users.
"""
from __future__ import annotations

import json
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

# Make sure the project root is on sys.path when running directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ------------------------------------------------------------------
# Run Alembic migrations so the schema is up-to-date before seeding.
# ------------------------------------------------------------------
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig

alembic_cfg = AlembicConfig(str(PROJECT_ROOT / "alembic.ini"))
alembic_cfg.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
alembic_command.upgrade(alembic_cfg, "head")

# Now import app modules (schema already exists).
from app.infrastructure.db.database_session import SessionLocal
from app.infrastructure.db.sqlalchemy_models import (
    User,
    UserStreak,
    DailyGoal,
    XPLog,
    Friend,
    UserLessonProgress,
    UserTopicMastery,
    ReviewItem,
    LessonTemplate,
    LessonAttempt,
    LessonAnswer,
    LearnSession,
    StorySession,
)
from app.infrastructure.security.passlib_password_hasher import PasslibPasswordHasher

hasher = PasslibPasswordHasher()
PASSWORD = "password"

# ------------------------------------------------------------------ #
# Seed data definitions                                               #
# ------------------------------------------------------------------ #

USERS = [
    {"username": "alice",   "xp_goal": 50,  "lessons_goal": 2, "streak": 7},
    {"username": "bob",     "xp_goal": 100, "lessons_goal": 3, "streak": 3},
    {"username": "charlie", "xp_goal": 30,  "lessons_goal": 1, "streak": 0},
]

LANGUAGES = ["romanian", "dutch"]
TOPICS = ["grammar", "pronouns", "nouns"]
DIFFICULTIES = ["easy", "medium", "hard"]

# A small hand-crafted lesson template (questions_json kept short for demo).
LESSON_TEMPLATE_SEED = {
    "language": "romanian",
    "category": "GENERAL_NOTIONS",
    "scenario": None,
    "theme": "subject_pronouns",
    "difficulty": "easy",
    "text_target": "Eu sunt un student. Tu ești profesor.",
    "translation_en": "I am a student. You are a teacher.",
    "explanations_json": json.dumps(
        [
            {"term": "Eu", "explanation": "First-person singular pronoun (I)"},
            {"term": "Tu", "explanation": "Second-person singular pronoun (you, informal)"},
        ]
    ),
    "questions_json": json.dumps(
        [
            {
                "type": "translate",
                "prompt": "Translate: 'I am a student.'",
                "answer": "Eu sunt un student.",
            },
            {
                "type": "fill",
                "prompt": "Complete: '___ ești profesor.' (you)",
                "answer": "Tu",
            },
        ]
    ),
}


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def _get_or_create_user(db, username: str) -> User:
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        print(f"  [skip] user '{username}' already exists (id={existing.id})")
        return existing
    u = User(username=username, password_hash=hasher.hash(PASSWORD))
    db.add(u)
    db.flush()  # get auto-generated id
    print(f"  [create] user '{username}' (id={u.id})")
    return u


def _ensure_streak(db, user_id: int, streak: int) -> None:
    if db.query(UserStreak).filter(UserStreak.user_id == user_id).first():
        return
    today = date.today()
    db.add(
        UserStreak(
            user_id=user_id,
            current_streak=streak,
            last_activity_date=today if streak > 0 else None,
            freeze_tokens=2,
        )
    )


def _ensure_daily_goal(db, user_id: int, xp_goal: int, lessons_goal: int) -> None:
    if db.query(DailyGoal).filter(DailyGoal.user_id == user_id).first():
        return
    db.add(DailyGoal(user_id=user_id, xp_goal=xp_goal, lessons_goal=lessons_goal))


def _add_xp_logs(db, user_id: int) -> None:
    if db.query(XPLog).filter(XPLog.user_id == user_id).first():
        return
    for day_offset, (source_type, reason, base, bonus) in enumerate(
        [
            ("LEARN_PASS", "Completed subject_pronouns lesson", 20, 5),
            ("CHALLENGE_CORRECT", "Daily challenge correct", 10, 3),
            ("REVIEW_CORRECT", "Flashcard review", 4, 0),
        ]
    ):
        db.add(
            XPLog(
                user_id=user_id,
                source_type=source_type,
                reason=reason,
                source_id=str(uuid.uuid4()),
                base_xp=base,
                bonus_xp=bonus,
                multiplier=1.0,
                final_xp=base + bonus,
                streak_day=day_offset + 1,
                created_at=datetime.utcnow() - timedelta(days=day_offset),
            )
        )


def _add_topic_mastery(db, user_id: int, language: str) -> None:
    for topic in TOPICS:
        exists = (
            db.query(UserTopicMastery)
            .filter(
                UserTopicMastery.user_id == user_id,
                UserTopicMastery.language == language,
                UserTopicMastery.topic == topic,
            )
            .first()
        )
        if exists:
            continue
        db.add(
            UserTopicMastery(
                user_id=user_id,
                language=language,
                topic=topic,
                mastery=0.6,
                attempts=5,
                correct=3,
                wrong=2,
                current_difficulty="easy",
            )
        )


def _add_lesson_progress(db, user_id: int, language: str) -> None:
    if (
        db.query(UserLessonProgress)
        .filter(
            UserLessonProgress.user_id == user_id,
            UserLessonProgress.language == language,
        )
        .first()
    ):
        return
    db.add(
        UserLessonProgress(
            user_id=user_id,
            language=language,
            lesson_order=1,
            lesson_id=str(uuid.uuid4()),
            completed=True,
            completed_at=datetime.utcnow() - timedelta(days=1),
        )
    )


def _ensure_friend(db, requester_id: int, receiver_id: int) -> None:
    exists = (
        db.query(Friend)
        .filter(Friend.requester_id == requester_id, Friend.receiver_id == receiver_id)
        .first()
    )
    if exists:
        return
    db.add(Friend(requester_id=requester_id, receiver_id=receiver_id, status="ACCEPTED"))


def _get_or_create_lesson_template(db) -> LessonTemplate:
    tmpl = (
        db.query(LessonTemplate)
        .filter(
            LessonTemplate.language == LESSON_TEMPLATE_SEED["language"],
            LessonTemplate.theme == LESSON_TEMPLATE_SEED["theme"],
        )
        .first()
    )
    if tmpl:
        return tmpl
    tmpl = LessonTemplate(id=str(uuid.uuid4()), **LESSON_TEMPLATE_SEED)
    db.add(tmpl)
    db.flush()
    print(f"  [create] lesson_template '{tmpl.theme}' (id={tmpl.id})")
    return tmpl


def _add_lesson_attempt(db, user_id: int, template_id: str) -> None:
    if (
        db.query(LessonAttempt)
        .filter(
            LessonAttempt.user_id == user_id,
            LessonAttempt.lesson_template_id == template_id,
        )
        .first()
    ):
        return
    attempt_id = str(uuid.uuid4())
    db.add(
        LessonAttempt(
            id=attempt_id,
            user_id=user_id,
            lesson_template_id=template_id,
            status="COMPLETED",
            current_index=2,
            correct_count=2,
            total_questions=2,
            attempt_number=1,
            score=100,
            passed=True,
            xp_awarded=True,
            xp_amount=25,
            submitted_at=datetime.utcnow() - timedelta(hours=2),
        )
    )
    # Add the answers too
    for idx, (q_text, user_ans, correct_ans) in enumerate(
        [
            ("Translate: 'I am a student.'", "Eu sunt un student.", "Eu sunt un student."),
            ("Complete: '___ ești profesor.' (you)", "Tu", "Tu"),
        ]
    ):
        db.add(
            LessonAnswer(
                attempt_id=attempt_id,
                question_index=idx,
                question_type="translate" if idx == 0 else "fill",
                question_text=q_text,
                user_answer=user_ans,
                correct_answer=correct_ans,
                is_correct=True,
                feedback="Correct!",
            )
        )


def _add_review_items(db, user_id: int, language: str) -> None:
    if (
        db.query(ReviewItem)
        .filter(ReviewItem.user_id == user_id, ReviewItem.language == language)
        .first()
    ):
        return
    for prompt, answer in [
        ("Translate: 'I'", "Eu"),
        ("Translate: 'You (informal)'", "Tu"),
    ]:
        db.add(
            ReviewItem(
                id=str(uuid.uuid4()),
                user_id=user_id,
                language=language,
                topic="pronouns",
                source_type="LESSON",
                source_id=str(uuid.uuid4()),
                prompt=prompt,
                answer=answer,
                next_review_at=datetime.utcnow() + timedelta(days=1),
                interval_days=1,
                ease_factor=2.5,
            )
        )


# ------------------------------------------------------------------ #
# Main                                                                #
# ------------------------------------------------------------------ #

def main() -> None:
    db = SessionLocal()
    try:
        print("\n=== Seeding users ===")
        user_objs: list[User] = []
        for spec in USERS:
            u = _get_or_create_user(db, spec["username"])
            _ensure_streak(db, u.id, spec["streak"])
            _ensure_daily_goal(db, u.id, spec["xp_goal"], spec["lessons_goal"])
            _add_xp_logs(db, u.id)
            for lang in LANGUAGES:
                _add_topic_mastery(db, u.id, lang)
                _add_lesson_progress(db, u.id, lang)
                _add_review_items(db, u.id, lang)
            user_objs.append(u)

        db.flush()

        print("\n=== Seeding friendships ===")
        # alice <-> bob (accepted), charlie -> alice (pending)
        if len(user_objs) >= 2:
            _ensure_friend(db, user_objs[0].id, user_objs[1].id)
            _ensure_friend(db, user_objs[1].id, user_objs[0].id)
        if len(user_objs) >= 3:
            pending = (
                db.query(Friend)
                .filter(
                    Friend.requester_id == user_objs[2].id,
                    Friend.receiver_id == user_objs[0].id,
                )
                .first()
            )
            if not pending:
                db.add(
                    Friend(
                        requester_id=user_objs[2].id,
                        receiver_id=user_objs[0].id,
                        status="PENDING",
                    )
                )
            print(f"  [create/skip] charlie -> alice friendship")

        print("\n=== Seeding lesson templates & attempts ===")
        tmpl = _get_or_create_lesson_template(db)
        for u in user_objs:
            _add_lesson_attempt(db, u.id, tmpl.id)

        db.commit()
        print("\n✅  Seeding complete!\n")
        print("Demo credentials (password for all: 'password')")
        print("  username: alice")
        print("  username: bob")
        print("  username: charlie")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

