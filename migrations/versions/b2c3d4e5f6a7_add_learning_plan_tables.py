"""add learning plan tables

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-05-03

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'b2c3d4e5f6a7'
down_revision = 'a1b2c3d4e5f6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'learning_module_attempts',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('module_id', sa.String(100), nullable=False, index=True),
        sa.Column('module_version', sa.Integer, nullable=False, default=1),
        sa.Column('language', sa.String(20), nullable=False, index=True),
        sa.Column('mode', sa.String(20), nullable=False, default='LEARN'),
        sa.Column('status', sa.String(20), nullable=False, default='IN_PROGRESS', index=True),
        sa.Column('started_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), index=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
    )

    op.create_table(
        'learning_criterion_progress',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('module_id', sa.String(100), nullable=False, index=True),
        sa.Column('criterion_id', sa.String(100), nullable=False, index=True),
        sa.Column('language', sa.String(20), nullable=False, default='', index=True),
        sa.Column('passed', sa.Boolean, nullable=False, default=False),
        sa.Column('attempts', sa.Integer, nullable=False, default=0),
        sa.Column('first_passed_at', sa.DateTime, nullable=True),
        sa.Column('last_attempted_at', sa.DateTime, nullable=True),
    )

    op.create_table(
        'learning_telemetry_events',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('attempt_id', sa.String(36), sa.ForeignKey('learning_module_attempts.id'), nullable=False, index=True),
        sa.Column('criterion_id', sa.String(100), nullable=True, index=True),
        sa.Column('event_type', sa.String(50), nullable=False, index=True),
        sa.Column('is_correct', sa.Boolean, nullable=True),
        sa.Column('response_time_ms', sa.Integer, nullable=True),
        sa.Column('payload_json', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), index=True),
    )


def downgrade() -> None:
    op.drop_table('learning_telemetry_events')
    op.drop_table('learning_criterion_progress')
    op.drop_table('learning_module_attempts')

