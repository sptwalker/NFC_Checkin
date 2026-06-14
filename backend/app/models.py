import enum
from datetime import date, datetime, time
from typing import Any

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Table,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.security import utc_now
from app.database import Base


class UserStatus(str, enum.Enum):
    active = "active"
    disabled = "disabled"


class RepeatType(str, enum.Enum):
    once = "once"
    daily = "daily"
    workday = "workday"
    weekly = "weekly"


class CompletionRule(str, enum.Enum):
    any = "any"
    all = "all"
    at_least = "at_least"


class RewardRuleType(str, enum.Enum):
    streak = "streak"
    special = "special"


class PointTransactionType(str, enum.Enum):
    checkin = "checkin"
    streak_bonus = "streak_bonus"
    special_bonus = "special_bonus"
    adjustment = "adjustment"


user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

user_departments = Table(
    "user_departments",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("department_id", ForeignKey("departments.id", ondelete="CASCADE"), primary_key=True),
)

task_points = Table(
    "task_points",
    Base.metadata,
    Column("task_id", ForeignKey("checkin_tasks.id", ondelete="CASCADE"), primary_key=True),
    Column("point_id", ForeignKey("nfc_points.id", ondelete="CASCADE"), primary_key=True),
)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class Role(Base, TimestampMixin):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(255), default="")

    users: Mapped[list["User"]] = relationship(secondary=user_roles, back_populates="roles")


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feishu_department_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    parent_feishu_department_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    users: Mapped[list["User"]] = relationship(secondary=user_departments, back_populates="departments")


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feishu_open_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    feishu_user_id: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    mobile: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default=UserStatus.active.value, index=True)
    total_points: Mapped[int] = mapped_column(Integer, default=0, index=True)

    roles: Mapped[list[Role]] = relationship(secondary=user_roles, back_populates="users")
    departments: Mapped[list[Department]] = relationship(
        secondary=user_departments, back_populates="users"
    )
    checkin_scans: Mapped[list["CheckinScan"]] = relationship(back_populates="user")
    checkin_records: Mapped[list["CheckinRecord"]] = relationship(back_populates="user")
    point_transactions: Mapped[list["PointTransaction"]] = relationship(back_populates="user")

    @property
    def role_names(self) -> list[str]:
        return [role.name for role in self.roles]

    @property
    def is_admin(self) -> bool:
        return bool({"admin", "super_admin"}.intersection(self.role_names))


class NfcPoint(Base, TimestampMixin):
    __tablename__ = "nfc_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    location: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    signature_secret: Mapped[str] = mapped_column(String(128))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    tasks: Mapped[list["CheckinTask"]] = relationship(secondary=task_points, back_populates="points")
    checkin_scans: Mapped[list["CheckinScan"]] = relationship(back_populates="point")
    checkin_records: Mapped[list["CheckinRecord"]] = relationship(back_populates="point")


class CheckinTask(Base, TimestampMixin):
    __tablename__ = "checkin_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(128), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    repeat_type: Mapped[str] = mapped_column(String(32), default=RepeatType.once.value, index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    weekdays: Mapped[list[int]] = mapped_column(JSON, default=list)
    completion_rule: Mapped[str] = mapped_column(
        String(32), default=CompletionRule.any.value, index=True
    )
    required_point_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    base_points: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    points: Mapped[list[NfcPoint]] = relationship(secondary=task_points, back_populates="tasks")
    checkin_scans: Mapped[list["CheckinScan"]] = relationship(back_populates="task")
    checkin_records: Mapped[list["CheckinRecord"]] = relationship(back_populates="task")
    reward_rules: Mapped[list["RewardRule"]] = relationship(back_populates="task")


class CheckinScan(Base, TimestampMixin):
    __tablename__ = "checkin_scans"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "task_id", "point_id", "date_key", name="uq_checkin_scan_once_per_point_day"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("checkin_tasks.id", ondelete="CASCADE"), index=True)
    point_id: Mapped[int] = mapped_column(ForeignKey("nfc_points.id", ondelete="CASCADE"), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
    date_key: Mapped[date] = mapped_column(Date, index=True)

    user: Mapped[User] = relationship(back_populates="checkin_scans")
    task: Mapped[CheckinTask] = relationship(back_populates="checkin_scans")
    point: Mapped[NfcPoint] = relationship(back_populates="checkin_scans")


class CheckinRecord(Base, TimestampMixin):
    __tablename__ = "checkin_records"
    __table_args__ = (
        UniqueConstraint("user_id", "task_id", "date_key", name="uq_checkin_once_per_task_day"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("checkin_tasks.id", ondelete="CASCADE"), index=True)
    point_id: Mapped[int] = mapped_column(ForeignKey("nfc_points.id", ondelete="CASCADE"), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
    date_key: Mapped[date] = mapped_column(Date, index=True)
    base_points: Mapped[int] = mapped_column(Integer, default=0)
    bonus_points: Mapped[int] = mapped_column(Integer, default=0)
    total_points: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped[User] = relationship(back_populates="checkin_records")
    task: Mapped[CheckinTask] = relationship(back_populates="checkin_records")
    point: Mapped[NfcPoint] = relationship(back_populates="checkin_records")
    transactions: Mapped[list["PointTransaction"]] = relationship(back_populates="checkin_record")


class PointTransaction(Base, TimestampMixin):
    __tablename__ = "point_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    checkin_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("checkin_records.id", ondelete="SET NULL"), nullable=True, index=True
    )
    transaction_type: Mapped[str] = mapped_column(String(32), index=True)
    points: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(255), default="")
    meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    user: Mapped[User] = relationship(back_populates="point_transactions")
    checkin_record: Mapped[CheckinRecord | None] = relationship(back_populates="transactions")


class RewardRule(Base, TimestampMixin):
    __tablename__ = "reward_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    rule_type: Mapped[str] = mapped_column(String(32), index=True)
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("checkin_tasks.id", ondelete="CASCADE"), nullable=True, index=True
    )
    threshold_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bonus_points: Mapped[int] = mapped_column(Integer, default=0)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    task: Mapped[CheckinTask | None] = relationship(back_populates="reward_rules")


class Announcement(Base, TimestampMixin):
    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(128), index=True)
    content: Mapped[str] = mapped_column(Text)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(128))
    content: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class AdminAuditLog(Base, TimestampMixin):
    __tablename__ = "admin_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(128), index=True)
    target_type: Mapped[str] = mapped_column(String(64), index=True)
    target_id: Mapped[str] = mapped_column(String(64), default="")
    detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
