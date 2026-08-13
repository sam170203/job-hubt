"""Link feedback records to canonical tracker state.

Add nullable ``tracker_state_id`` columns to the feedback tables so new
records can reference ``tracker_states.id`` directly. Legacy ``application_id``
columns are left intact for historical rows.

Revision ID: 0003
Revises: 0002
Create Date: 2026-08-13
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    feedback_tables = ["rejection_details", "interview_rounds", "offers"]
    for table in feedback_tables:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "tracker_state_id",
                    sa.Integer(),
                    sa.ForeignKey("tracker_states.id"),
                    nullable=True,
                )
            )
            batch_op.create_index(
                f"ix_{table}_tracker_state_id", ["tracker_state_id"]
            )


def downgrade() -> None:
    feedback_tables = ["rejection_details", "interview_rounds", "offers"]
    for table in feedback_tables:
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f"ix_{table}_tracker_state_id")
            batch_op.drop_column("tracker_state_id")
