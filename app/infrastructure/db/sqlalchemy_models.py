from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text, text
from sqlalchemy.orm import mapped_column

from app.infrastructure.db.database_session import Base

# Portable server-side timestamp default (ANSI SQL — works on SQLite & MSSQL)
_NOW = text("CURRENT_TIMESTAMP")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=_NOW)


class Friend(Base):
    __tablename__ = "friends"
    id = Column(Integer, primary_key=True)
    requester_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="PENDING", index=True)
    created_at = Column(DateTime, server_default=_NOW)


class XPLog(Base):
    __tablename__ = "xp_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    source_type = Column(String(50), nullable=False, index=True)
    reason = Column(String(255), nullable=False, default="")
    source_id = Column(String(64), nullable=True)
    base_xp = Column(Integer, nullable=False, default=0)
    bonus_xp = Column(Integer, nullable=False, default=0)
    multiplier = Column(Float, nullable=False, default=1.0)
    final_xp = Column(Integer, nullable=False, default=0)
    streak_day = Column(Integer, nullable=False, default=0)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=_NOW, index=True)


class UserStreak(Base):
    __tablename__ = "user_streaks"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    current_streak = Column(Integer, nullable=False, default=0)
    last_activity_date = Column(Date, nullable=True)
    freeze_tokens = Column(Integer, nullable=False, default=1)
    used_freezes = Column(Integer, nullable=False, default=0)
    recoveries_used = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class DailyGoal(Base):
    __tablename__ = "daily_goals"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    xp_goal = Column(Integer, nullable=False, default=50)
    lessons_goal = Column(Integer, nullable=False, default=1)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class UserLessonProgress(Base):
    __tablename__ = "user_lesson_progress"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    lesson_order = Column(Integer, nullable=False)
    lesson_id = Column(String(36), nullable=True)
    completed = Column(Boolean, nullable=False, default=False)
    completed_at = Column(DateTime, server_default=_NOW)


class UserTopicMastery(Base):
    __tablename__ = "user_topic_mastery"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    topic = Column(String(80), nullable=False, index=True)
    mastery = Column(Float, nullable=False, default=0.50)
    attempts = Column(Integer, nullable=False, default=0)
    correct = Column(Integer, nullable=False, default=0)
    wrong = Column(Integer, nullable=False, default=0)
    current_difficulty = Column(String(20), nullable=False, default="easy")
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class ReviewItem(Base):
    __tablename__ = "review_items"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    topic = Column(String(80), nullable=False, index=True)
    source_type = Column(String(30), nullable=False)
    source_id = Column(String(64), nullable=False)
    prompt = Column(Text, nullable=False)
    answer = Column(String(500), nullable=False)
    next_review_at = Column(DateTime, server_default=_NOW, index=True)
    interval_days = Column(Integer, nullable=False, default=1)
    ease_factor = Column(Float, nullable=False, default=2.5)
    repetitions = Column(Integer, nullable=False, default=0)
    last_result = Column(Boolean, nullable=True)
    created_at = Column(DateTime, server_default=_NOW)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class LearnThemeHistory(Base):
    __tablename__ = "learn_theme_history"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    category = Column(String(30), nullable=False, index=True)
    scenario = Column(String(50), nullable=True)
    theme = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, server_default=_NOW, index=True)


class ChallengeSession(Base):
    __tablename__ = "challenge_sessions"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False)
    topic = Column(String(50), nullable=False)
    difficulty = Column(String(20), nullable=False, default="medium")
    q_type = Column(String(20), nullable=False)
    prompt = Column(Text, nullable=False)
    answer = Column(String(400), nullable=False)
    awarded = Column(Boolean, nullable=False, default=False)
    duration_seconds = Column(Integer, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=_NOW, index=True)


class StorySession(Base):
    __tablename__ = "story_sessions"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False)
    history = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=_NOW)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class LearnSession(Base):
    __tablename__ = "learn_sessions"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    category = Column(String(30), nullable=False, index=True)
    scenario = Column(String(50), nullable=True)
    difficulty = Column(String(20), nullable=False, default="medium")
    topic_focus = Column(String(100), nullable=True)
    lesson_order = Column(Integer, nullable=True)
    payload = Column(Text, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    passed = Column(Boolean, nullable=False, default=False)
    xp_awarded = Column(Boolean, nullable=False, default=False)
    duration_seconds = Column(Integer, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=_NOW)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class LessonTemplate(Base):
    __tablename__ = "lesson_templates"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    language = Column(String(20), nullable=False, index=True)
    category = Column(String(30), nullable=False, index=True)
    scenario = Column(String(50), nullable=True)
    theme = Column(String(100), nullable=False, index=True)
    difficulty = Column(String(20), nullable=False, default="medium", index=True)
    text_target = Column(Text, nullable=False)
    translation_en = Column(Text, nullable=False)
    explanations_json = Column(Text, nullable=False)
    questions_json = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=_NOW, index=True)


class LessonAttempt(Base):
    __tablename__ = "lesson_attempts"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    lesson_template_id = Column(String(36), ForeignKey("lesson_templates.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="STARTED", index=True)
    current_index = Column(Integer, nullable=False, default=0)
    correct_count = Column(Integer, nullable=False, default=0)
    total_questions = Column(Integer, nullable=False, default=10)
    attempt_number = Column(Integer, nullable=False, default=1)
    score = Column(Integer, nullable=False, default=0)
    passed = Column(Boolean, nullable=False, default=False)
    xp_awarded = Column(Boolean, nullable=False, default=False)
    xp_amount = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime, server_default=_NOW, index=True)
    submitted_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class LessonAnswer(Base):
    __tablename__ = "lesson_answers"
    id = Column(Integer, primary_key=True)
    attempt_id = Column(String(36), ForeignKey("lesson_attempts.id"), nullable=False, index=True)
    question_index = Column(Integer, nullable=False, index=True)
    question_type = Column(String(20), nullable=False)
    question_text = Column(Text, nullable=False)
    user_answer = Column(Text, nullable=False)
    correct_answer = Column(Text, nullable=False)
    is_correct = Column(Boolean, nullable=False, default=False)
    feedback = Column(Text, nullable=True)
    answered_at = Column(DateTime, server_default=_NOW, index=True)


class SpeakingSession(Base):
    __tablename__ = "speaking_sessions"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    scenario = Column(String(50), nullable=False, index=True)
    difficulty = Column(String(20), nullable=False, default="easy")
    status = Column(String(20), nullable=False, default="ACTIVE", index=True)
    instructions = Column(Text, nullable=False)
    total_turns = Column(Integer, nullable=False, default=0)
    average_score = Column(Float, nullable=True)
    started_at = Column(DateTime, server_default=_NOW, index=True)
    ended_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class SpeakingTurn(Base):
    __tablename__ = "speaking_turns"
    id = Column(Integer, primary_key=True)
    session_id = Column(String(36), ForeignKey("speaking_sessions.id"), nullable=False, index=True)
    turn_index = Column(Integer, nullable=False, index=True)
    role = Column(String(20), nullable=False)
    transcript = Column(Text, nullable=False)
    evaluation_json = Column(Text, nullable=True)
    language_score = Column(Integer, nullable=True)
    meaning_score = Column(Integer, nullable=True)
    grammar_score = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default=_NOW, index=True)


class BattleLobby(Base):
    __tablename__ = "battle_lobbies"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String(8), unique=True, nullable=False, index=True)
    host_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    language = Column(String(20), nullable=False)
    topic = Column(String(50), nullable=False)
    difficulty = Column(String(20), nullable=False, default="medium")
    num_questions = Column(Integer, nullable=False, default=5)
    max_players = Column(Integer, nullable=False, default=2)
    status = Column(String(20), nullable=False, default="WAITING", index=True)
    created_at = Column(DateTime, server_default=_NOW)
    updated_at = Column(DateTime, server_default=_NOW, onupdate=datetime.utcnow)


class BattleSession(Base):
    __tablename__ = "battle_sessions"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lobby_id = Column(String(36), ForeignKey("battle_lobbies.id"), nullable=False, index=True)
    players_json = Column(Text, nullable=False, default="[]")
    questions_json = Column(Text, nullable=True)
    scores_json = Column(Text, nullable=True)
    winner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    started_at = Column(DateTime, server_default=_NOW)
    ended_at = Column(DateTime, nullable=True)


class RequestLog(Base):
    """Verbose HTTP request/response log persisted to the database."""
    __tablename__ = "request_logs"
    id = Column(Integer, primary_key=True)
    method = Column(String(10), nullable=False, index=True)
    path = Column(String(500), nullable=False, index=True)
    query_params = Column(Text, nullable=True)
    request_body = Column(Text, nullable=True)
    status_code = Column(Integer, nullable=True, index=True)
    process_time_ms = Column(Float, nullable=True)
    client_ip = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    error_detail = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=_NOW, index=True)


# ---------------------------------------------------------------------------
# Learning Plan (DAG-based structured learning)
# ---------------------------------------------------------------------------

class LearningModuleAttempt(Base):
    __tablename__ = "learning_module_attempts"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    module_id = Column(String(100), nullable=False, index=True)
    module_version = Column(Integer, nullable=False, default=1)
    language = Column(String(20), nullable=False, index=True)
    mode = Column(String(20), nullable=False, default="LEARN")       # LEARN | REVISION
    status = Column(String(20), nullable=False, default="IN_PROGRESS", index=True)  # IN_PROGRESS | COMPLETED | ABANDONED
    started_at = Column(DateTime, server_default=_NOW, index=True)
    completed_at = Column(DateTime, nullable=True)


class LearningCriterionProgress(Base):
    __tablename__ = "learning_criterion_progress"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    module_id = Column(String(100), nullable=False, index=True)
    criterion_id = Column(String(100), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    passed = Column(Boolean, nullable=False, default=False)
    attempts = Column(Integer, nullable=False, default=0)
    first_passed_at = Column(DateTime, nullable=True)
    last_attempted_at = Column(DateTime, nullable=True)


class LearningTelemetryEvent(Base):
    __tablename__ = "learning_telemetry_events"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    attempt_id = Column(String(36), ForeignKey("learning_module_attempts.id"), nullable=False, index=True)
    criterion_id = Column(String(100), nullable=True, index=True)
    event_type = Column(String(50), nullable=False, index=True)   # e.g. EXERCISE_ANSWER, HINT_REQUESTED
    is_correct = Column(Boolean, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    payload_json = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=_NOW, index=True)


class ModuleCriterionLesson(Base):
    """Lazily generated lesson content for a single module criterion.

    Shared across all students — keyed on (module_id, criterion_id, language).
    Generated once by the LLM and cached here permanently.
    """
    __tablename__ = "module_criterion_lessons"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    module_id = Column(String(100), nullable=False, index=True)
    criterion_id = Column(String(100), nullable=False, index=True)
    language = Column(String(20), nullable=False, index=True)
    content = Column(Text, nullable=False)
    generated_at = Column(DateTime, server_default=_NOW, index=True)


# ---------------------------------------------------------------------------
# AI Call Logging
# ---------------------------------------------------------------------------

class AICallLog(Base):
    """Persists every LLM chat-completion call — full context, response, and usage metrics."""
    __tablename__ = "ai_call_logs"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    caller = Column(String(150), nullable=False, index=True)   # e.g. "OpenAILanguageTutor.challenge"
    model = Column(String(100), nullable=False, index=True)
    messages_json = Column(Text, nullable=False)               # full conversation context sent to the API
    response_text = Column(Text, nullable=True)                # first choice content
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    error = Column(Text, nullable=True)                        # set when the call raised an exception
    created_at = Column(DateTime, server_default=_NOW, index=True)



