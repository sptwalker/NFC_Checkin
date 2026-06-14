"""task point completion rules

Revision ID: 0002_task_point_rules
Revises: 0001_initial
Create Date: 2026-06-14 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_task_point_rules"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "checkin_tasks",
        sa.Column("completion_rule", sa.String(length=32), nullable=False, server_default="any"),
    )
    op.add_column("checkin_tasks", sa.Column("required_point_count", sa.Integer(), nullable=True))
    op.create_index(
        op.f("ix_checkin_tasks_completion_rule"),
        "checkin_tasks",
        ["completion_rule"],
        unique=False,
    )

    op.create_table(
        "checkin_scans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("point_id", sa.Integer(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_key", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["point_id"], ["nfc_points.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["checkin_tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "user_id", "task_id", "point_id", "date_key", name="uq_checkin_scan_once_per_point_day"
        ),
    )
    op.create_index(op.f("ix_checkin_scans_date_key"), "checkin_scans", ["date_key"], unique=False)
    op.create_index(
        op.f("ix_checkin_scans_occurred_at"), "checkin_scans", ["occurred_at"], unique=False
    )
    op.create_index(op.f("ix_checkin_scans_point_id"), "checkin_scans", ["point_id"], unique=False)
    op.create_index(op.f("ix_checkin_scans_task_id"), "checkin_scans", ["task_id"], unique=False)
    op.create_index(op.f("ix_checkin_scans_user_id"), "checkin_scans", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_checkin_scans_user_id"), table_name="checkin_scans")
    op.drop_index(op.f("ix_checkin_scans_task_id"), table_name="checkin_scans")
    op.drop_index(op.f("ix_checkin_scans_point_id"), table_name="checkin_scans")
    op.drop_index(op.f("ix_checkin_scans_occurred_at"), table_name="checkin_scans")
    op.drop_index(op.f("ix_checkin_scans_date_key"), table_name="checkin_scans")
    op.drop_table("checkin_scans")
    op.drop_index(op.f("ix_checkin_tasks_completion_rule"), table_name="checkin_tasks")
    op.drop_column("checkin_tasks", "required_point_count")
    op.drop_column("checkin_tasks", "completion_rule")

