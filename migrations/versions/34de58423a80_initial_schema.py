"""initial schema

Revision ID: 34de58423a80
Revises:
Create Date: 2026-05-03 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "34de58423a80"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(100), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )
    op.create_index("ix_users_username", "users", ["username"])

    op.create_table(
        "friends",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("requester_id", sa.Integer(), nullable=False),
        sa.Column("receiver_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["requester_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["receiver_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_friends_requester_id", "friends", ["requester_id"])
    op.create_index("ix_friends_receiver_id", "friends", ["receiver_id"])
    op.create_index("ix_friends_status", "friends", ["status"])

    op.create_table(
        "xp_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column("source_id", sa.String(64), nullable=True),
        sa.Column("base_xp", sa.Integer(), nullable=False),
        sa.Column("bonus_xp", sa.Integer(), nullable=False),
        sa.Column("multiplier", sa.Float(), nullable=False),
        sa.Column("final_xp", sa.Integer(), nullable=False),
        sa.Column("streak_day", sa.Integer(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_xp_logs_user_id", "xp_logs", ["user_id"])
    op.create_index("ix_xp_logs_source_type", "xp_logs", ["source_type"])
    op.create_index("ix_xp_logs_created_at", "xp_logs", ["created_at"])

    op.create_table(
        "user_streaks",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("current_streak", sa.Integer(), nullable=False),
        sa.Column("last_activity_date", sa.Date(), nullable=True),
        sa.Column("freeze_tokens", sa.Integer(), nullable=False),
        sa.Column("used_freezes", sa.Integer(), nullable=False),
        sa.Column("recoveries_used", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "daily_goals",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("xp_goal", sa.Integer(), nullable=False),
        sa.Column("lessons_goal", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "user_lesson_progress",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("lesson_order", sa.Integer(), nullable=False),
        sa.Column("lesson_id", sa.String(36), nullable=True),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_lesson_progress_user_id", "user_lesson_progress", ["user_id"])
    op.create_index("ix_user_lesson_progress_language", "user_lesson_progress", ["language"])

    op.create_table(
        "user_topic_mastery",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("topic", sa.String(80), nullable=False),
        sa.Column("mastery", sa.Float(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Integer(), nullable=False),
        sa.Column("wrong", sa.Integer(), nullable=False),
        sa.Column("current_difficulty", sa.String(20), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_topic_mastery_user_id", "user_topic_mastery", ["user_id"])
    op.create_index("ix_user_topic_mastery_language", "user_topic_mastery", ["language"])
    op.create_index("ix_user_topic_mastery_topic", "user_topic_mastery", ["topic"])

    op.create_table(
        "review_items",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("topic", sa.String(80), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("source_id", sa.String(64), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("answer", sa.String(500), nullable=False),
        sa.Column("next_review_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("ease_factor", sa.Float(), nullable=False),
        sa.Column("repetitions", sa.Integer(), nullable=False),
        sa.Column("last_result", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_items_user_id", "review_items", ["user_id"])
    op.create_index("ix_review_items_language", "review_items", ["language"])
    op.create_index("ix_review_items_topic", "review_items", ["topic"])
    op.create_index("ix_review_items_next_review_at", "review_items", ["next_review_at"])

    op.create_table(
        "learn_theme_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("scenario", sa.String(50), nullable=True),
        sa.Column("theme", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_learn_theme_history_user_id", "learn_theme_history", ["user_id"])
    op.create_index("ix_learn_theme_history_language", "learn_theme_history", ["language"])
    op.create_index("ix_learn_theme_history_category", "learn_theme_history", ["category"])
    op.create_index("ix_learn_theme_history_theme", "learn_theme_history", ["theme"])
    op.create_index("ix_learn_theme_history_created_at", "learn_theme_history", ["created_at"])

    op.create_table(
        "challenge_sessions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("topic", sa.String(50), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("q_type", sa.String(20), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("answer", sa.String(400), nullable=False),
        sa.Column("awarded", sa.Boolean(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_challenge_sessions_user_id", "challenge_sessions", ["user_id"])
    op.create_index("ix_challenge_sessions_created_at", "challenge_sessions", ["created_at"])

    op.create_table(
        "story_sessions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("history", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_story_sessions_user_id", "story_sessions", ["user_id"])

    op.create_table(
        "learn_sessions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("scenario", sa.String(50), nullable=True),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("topic_focus", sa.String(100), nullable=True),
        sa.Column("lesson_order", sa.Integer(), nullable=True),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("xp_awarded", sa.Boolean(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_learn_sessions_user_id", "learn_sessions", ["user_id"])
    op.create_index("ix_learn_sessions_language", "learn_sessions", ["language"])
    op.create_index("ix_learn_sessions_category", "learn_sessions", ["category"])

    op.create_table(
        "lesson_templates",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("scenario", sa.String(50), nullable=True),
        sa.Column("theme", sa.String(100), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("text_target", sa.Text(), nullable=False),
        sa.Column("translation_en", sa.Text(), nullable=False),
        sa.Column("explanations_json", sa.Text(), nullable=False),
        sa.Column("questions_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_lesson_templates_language", "lesson_templates", ["language"])
    op.create_index("ix_lesson_templates_category", "lesson_templates", ["category"])
    op.create_index("ix_lesson_templates_theme", "lesson_templates", ["theme"])
    op.create_index("ix_lesson_templates_difficulty", "lesson_templates", ["difficulty"])
    op.create_index("ix_lesson_templates_created_at", "lesson_templates", ["created_at"])

    op.create_table(
        "lesson_attempts",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("lesson_template_id", sa.String(36), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("current_index", sa.Integer(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("xp_awarded", sa.Boolean(), nullable=False),
        sa.Column("xp_amount", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("submitted_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["lesson_template_id"], ["lesson_templates.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_lesson_attempts_user_id", "lesson_attempts", ["user_id"])
    op.create_index("ix_lesson_attempts_lesson_template_id", "lesson_attempts", ["lesson_template_id"])
    op.create_index("ix_lesson_attempts_status", "lesson_attempts", ["status"])
    op.create_index("ix_lesson_attempts_started_at", "lesson_attempts", ["started_at"])

    op.create_table(
        "lesson_answers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.String(36), nullable=False),
        sa.Column("question_index", sa.Integer(), nullable=False),
        sa.Column("question_type", sa.String(20), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("user_answer", sa.Text(), nullable=False),
        sa.Column("correct_answer", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=True),
        sa.Column("answered_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["attempt_id"], ["lesson_attempts.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_lesson_answers_attempt_id", "lesson_answers", ["attempt_id"])
    op.create_index("ix_lesson_answers_question_index", "lesson_answers", ["question_index"])
    op.create_index("ix_lesson_answers_answered_at", "lesson_answers", ["answered_at"])

    op.create_table(
        "speaking_sessions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("scenario", sa.String(50), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("total_turns", sa.Integer(), nullable=False),
        sa.Column("average_score", sa.Float(), nullable=True),
        sa.Column("started_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_speaking_sessions_user_id", "speaking_sessions", ["user_id"])
    op.create_index("ix_speaking_sessions_language", "speaking_sessions", ["language"])
    op.create_index("ix_speaking_sessions_scenario", "speaking_sessions", ["scenario"])
    op.create_index("ix_speaking_sessions_status", "speaking_sessions", ["status"])
    op.create_index("ix_speaking_sessions_started_at", "speaking_sessions", ["started_at"])

    op.create_table(
        "speaking_turns",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.String(36), nullable=False),
        sa.Column("turn_index", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=False),
        sa.Column("evaluation_json", sa.Text(), nullable=True),
        sa.Column("language_score", sa.Integer(), nullable=True),
        sa.Column("meaning_score", sa.Integer(), nullable=True),
        sa.Column("grammar_score", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["session_id"], ["speaking_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_speaking_turns_session_id", "speaking_turns", ["session_id"])
    op.create_index("ix_speaking_turns_turn_index", "speaking_turns", ["turn_index"])
    op.create_index("ix_speaking_turns_created_at", "speaking_turns", ["created_at"])

    op.create_table(
        "battle_lobbies",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("code", sa.String(8), nullable=False),
        sa.Column("host_id", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("topic", sa.String(50), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("num_questions", sa.Integer(), nullable=False),
        sa.Column("max_players", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.ForeignKeyConstraint(["host_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_battle_lobbies_code", "battle_lobbies", ["code"])
    op.create_index("ix_battle_lobbies_status", "battle_lobbies", ["status"])

    op.create_table(
        "battle_sessions",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("lobby_id", sa.String(36), nullable=False),
        sa.Column("players_json", sa.Text(), nullable=False),
        sa.Column("questions_json", sa.Text(), nullable=True),
        sa.Column("scores_json", sa.Text(), nullable=True),
        sa.Column("winner_id", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=True),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["lobby_id"], ["battle_lobbies.id"]),
        sa.ForeignKeyConstraint(["winner_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_battle_sessions_lobby_id", "battle_sessions", ["lobby_id"])


def downgrade() -> None:
    # Drop tables in reverse dependency order
    op.drop_table("battle_sessions")
    op.drop_table("battle_lobbies")
    op.drop_table("speaking_turns")
    op.drop_table("speaking_sessions")
    op.drop_table("lesson_answers")
    op.drop_table("lesson_attempts")
    op.drop_table("lesson_templates")
    op.drop_table("learn_sessions")
    op.drop_table("story_sessions")
    op.drop_table("challenge_sessions")
    op.drop_table("learn_theme_history")
    op.drop_table("review_items")
    op.drop_table("user_topic_mastery")
    op.drop_table("user_lesson_progress")
    op.drop_table("daily_goals")
    op.drop_table("user_streaks")
    op.drop_table("xp_logs")
    op.drop_table("friends")
    op.drop_table("users")

