"""Add resumes table and resume_id FK on tracker_states.

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-10
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resumes",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("filename_original", sa.String(255), nullable=False),
        sa.Column("filename_stored", sa.String(255), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("role_profile", sa.String(64), nullable=True),
        sa.Column("extracted_skills", sa.JSON(), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("uploaded_at", sa.DateTime(), nullable=False),
        sa.Column("version", sa.String(32), nullable=False, server_default="v1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("applications_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interviews_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("offers_count", sa.Integer(), nullable=False, server_default="0"),
    )

    with op.batch_alter_table("tracker_states") as batch_op:
        batch_op.add_column(
            sa.Column("resume_id", sa.String(36), sa.ForeignKey("resumes.id"), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table("tracker_states") as batch_op:
        batch_op.drop_column("resume_id")
    op.drop_table("resumes")
