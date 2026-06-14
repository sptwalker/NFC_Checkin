"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-14 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_roles_name"), "roles", ["name"], unique=True)

    op.create_table(
        "departments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("feishu_department_id", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("parent_feishu_department_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_departments_feishu_department_id"), "departments", ["feishu_department_id"], unique=True)
    op.create_index(op.f("ix_departments_name"), "departments", ["name"], unique=False)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("feishu_open_id", sa.String(length=128), nullable=False),
        sa.Column("feishu_user_id", sa.String(length=128), nullable=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("avatar_url", sa.String(length=500), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("mobile", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("total_points", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=False)
    op.create_index(op.f("ix_users_feishu_open_id"), "users", ["feishu_open_id"], unique=True)
    op.create_index(op.f("ix_users_feishu_user_id"), "users", ["feishu_user_id"], unique=True)
    op.create_index(op.f("ix_users_name"), "users", ["name"], unique=False)
    op.create_index(op.f("ix_users_status"), "users", ["status"], unique=False)
    op.create_index(op.f("ix_users_total_points"), "users", ["total_points"], unique=False)

    op.create_table(
        "nfc_points",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("signature_secret", sa.String(length=128), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_nfc_points_code"), "nfc_points", ["code"], unique=True)
    op.create_index(op.f("ix_nfc_points_is_active"), "nfc_points", ["is_active"], unique=False)
    op.create_index(op.f("ix_nfc_points_name"), "nfc_points", ["name"], unique=False)

    op.create_table(
        "checkin_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("repeat_type", sa.String(length=32), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("weekdays", sa.JSON(), nullable=False),
        sa.Column("base_points", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_checkin_tasks_is_active"), "checkin_tasks", ["is_active"], unique=False)
    op.create_index(op.f("ix_checkin_tasks_repeat_type"), "checkin_tasks", ["repeat_type"], unique=False)
    op.create_index(op.f("ix_checkin_tasks_title"), "checkin_tasks", ["title"], unique=False)

    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "role_id"),
    )
    op.create_table(
        "user_departments",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("department_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "department_id"),
    )
    op.create_table(
        "task_points",
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("point_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["point_id"], ["nfc_points.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["checkin_tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("task_id", "point_id"),
    )

    op.create_table(
        "reward_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("rule_type", sa.String(length=32), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=True),
        sa.Column("threshold_days", sa.Integer(), nullable=True),
        sa.Column("bonus_points", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["checkin_tasks.id"], ondelete="CASCADE"),
    )
    op.create_index(op.f("ix_reward_rules_is_active"), "reward_rules", ["is_active"], unique=False)
    op.create_index(op.f("ix_reward_rules_name"), "reward_rules", ["name"], unique=False)
    op.create_index(op.f("ix_reward_rules_rule_type"), "reward_rules", ["rule_type"], unique=False)
    op.create_index(op.f("ix_reward_rules_task_id"), "reward_rules", ["task_id"], unique=False)

    op.create_table(
        "announcements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=128), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_published", sa.Boolean(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(op.f("ix_announcements_is_published"), "announcements", ["is_published"], unique=False)
    op.create_index(op.f("ix_announcements_title"), "announcements", ["title"], unique=False)

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=128), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(op.f("ix_notifications_is_read"), "notifications", ["is_read"], unique=False)
    op.create_index(op.f("ix_notifications_user_id"), "notifications", ["user_id"], unique=False)

    op.create_table(
        "checkin_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("point_id", sa.Integer(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("date_key", sa.Date(), nullable=False),
        sa.Column("base_points", sa.Integer(), nullable=False),
        sa.Column("bonus_points", sa.Integer(), nullable=False),
        sa.Column("total_points", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["point_id"], ["nfc_points.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["checkin_tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "task_id", "date_key", name="uq_checkin_once_per_task_day"),
    )
    op.create_index(op.f("ix_checkin_records_date_key"), "checkin_records", ["date_key"], unique=False)
    op.create_index(op.f("ix_checkin_records_occurred_at"), "checkin_records", ["occurred_at"], unique=False)
    op.create_index(op.f("ix_checkin_records_point_id"), "checkin_records", ["point_id"], unique=False)
    op.create_index(op.f("ix_checkin_records_task_id"), "checkin_records", ["task_id"], unique=False)
    op.create_index(op.f("ix_checkin_records_user_id"), "checkin_records", ["user_id"], unique=False)

    op.create_table(
        "point_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("checkin_record_id", sa.Integer(), nullable=True),
        sa.Column("transaction_type", sa.String(length=32), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("meta", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["checkin_record_id"], ["checkin_records.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(op.f("ix_point_transactions_checkin_record_id"), "point_transactions", ["checkin_record_id"], unique=False)
    op.create_index(op.f("ix_point_transactions_transaction_type"), "point_transactions", ["transaction_type"], unique=False)
    op.create_index(op.f("ix_point_transactions_user_id"), "point_transactions", ["user_id"], unique=False)

    op.create_table(
        "admin_audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("admin_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=False),
        sa.Column("detail", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["admin_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index(op.f("ix_admin_audit_logs_action"), "admin_audit_logs", ["action"], unique=False)
    op.create_index(op.f("ix_admin_audit_logs_admin_user_id"), "admin_audit_logs", ["admin_user_id"], unique=False)
    op.create_index(op.f("ix_admin_audit_logs_target_type"), "admin_audit_logs", ["target_type"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_admin_audit_logs_target_type"), table_name="admin_audit_logs")
    op.drop_index(op.f("ix_admin_audit_logs_admin_user_id"), table_name="admin_audit_logs")
    op.drop_index(op.f("ix_admin_audit_logs_action"), table_name="admin_audit_logs")
    op.drop_table("admin_audit_logs")
    op.drop_index(op.f("ix_point_transactions_user_id"), table_name="point_transactions")
    op.drop_index(op.f("ix_point_transactions_transaction_type"), table_name="point_transactions")
    op.drop_index(op.f("ix_point_transactions_checkin_record_id"), table_name="point_transactions")
    op.drop_table("point_transactions")
    op.drop_index(op.f("ix_checkin_records_user_id"), table_name="checkin_records")
    op.drop_index(op.f("ix_checkin_records_task_id"), table_name="checkin_records")
    op.drop_index(op.f("ix_checkin_records_point_id"), table_name="checkin_records")
    op.drop_index(op.f("ix_checkin_records_occurred_at"), table_name="checkin_records")
    op.drop_index(op.f("ix_checkin_records_date_key"), table_name="checkin_records")
    op.drop_table("checkin_records")
    op.drop_index(op.f("ix_notifications_user_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_is_read"), table_name="notifications")
    op.drop_table("notifications")
    op.drop_index(op.f("ix_announcements_title"), table_name="announcements")
    op.drop_index(op.f("ix_announcements_is_published"), table_name="announcements")
    op.drop_table("announcements")
    op.drop_index(op.f("ix_reward_rules_task_id"), table_name="reward_rules")
    op.drop_index(op.f("ix_reward_rules_rule_type"), table_name="reward_rules")
    op.drop_index(op.f("ix_reward_rules_name"), table_name="reward_rules")
    op.drop_index(op.f("ix_reward_rules_is_active"), table_name="reward_rules")
    op.drop_table("reward_rules")
    op.drop_table("task_points")
    op.drop_table("user_departments")
    op.drop_table("user_roles")
    op.drop_index(op.f("ix_checkin_tasks_title"), table_name="checkin_tasks")
    op.drop_index(op.f("ix_checkin_tasks_repeat_type"), table_name="checkin_tasks")
    op.drop_index(op.f("ix_checkin_tasks_is_active"), table_name="checkin_tasks")
    op.drop_table("checkin_tasks")
    op.drop_index(op.f("ix_nfc_points_name"), table_name="nfc_points")
    op.drop_index(op.f("ix_nfc_points_is_active"), table_name="nfc_points")
    op.drop_index(op.f("ix_nfc_points_code"), table_name="nfc_points")
    op.drop_table("nfc_points")
    op.drop_index(op.f("ix_users_total_points"), table_name="users")
    op.drop_index(op.f("ix_users_status"), table_name="users")
    op.drop_index(op.f("ix_users_name"), table_name="users")
    op.drop_index(op.f("ix_users_feishu_user_id"), table_name="users")
    op.drop_index(op.f("ix_users_feishu_open_id"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
    op.drop_index(op.f("ix_departments_name"), table_name="departments")
    op.drop_index(op.f("ix_departments_feishu_department_id"), table_name="departments")
    op.drop_table("departments")
    op.drop_index(op.f("ix_roles_name"), table_name="roles")
    op.drop_table("roles")
