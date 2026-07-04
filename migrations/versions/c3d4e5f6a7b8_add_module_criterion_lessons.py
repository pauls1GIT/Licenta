"""add module_criterion_lessons table

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-05-03

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "c3d4e5f6a7b8"
down_revision = "b2c3d4e5f6a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "module_criterion_lessons",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("module_id", sa.String(100), nullable=False),
        sa.Column("criterion_id", sa.String(100), nullable=False),
        sa.Column("language", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "generated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_mcl_module_id", "module_criterion_lessons", ["module_id"])
    op.create_index("ix_mcl_criterion_id", "module_criterion_lessons", ["criterion_id"])
    op.create_index("ix_mcl_language", "module_criterion_lessons", ["language"])
    op.create_index("ix_mcl_generated_at", "module_criterion_lessons", ["generated_at"])
    # Unique constraint: only one lesson per (module, criterion, language)
    op.create_index(
        "uq_mcl_module_criterion_language",
        "module_criterion_lessons",
        ["module_id", "criterion_id", "language"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_mcl_module_criterion_language", table_name="module_criterion_lessons")
    op.drop_index("ix_mcl_generated_at", table_name="module_criterion_lessons")
    op.drop_index("ix_mcl_language", table_name="module_criterion_lessons")
    op.drop_index("ix_mcl_criterion_id", table_name="module_criterion_lessons")
    op.drop_index("ix_mcl_module_id", table_name="module_criterion_lessons")
    op.drop_table("module_criterion_lessons")

