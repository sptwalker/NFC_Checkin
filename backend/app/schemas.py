from datetime import date, datetime, time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoleRead(BaseModel):
    id: int
    name: str
    description: str = ""

    model_config = ConfigDict(from_attributes=True)


class UserRead(BaseModel):
    id: int
    feishu_open_id: str
    feishu_user_id: str | None = None
    name: str
    avatar_url: str | None = None
    email: str | None = None
    mobile: str | None = None
    status: str
    total_points: int
    roles: list[RoleRead] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MeRead(UserRead):
    is_admin: bool = False


class UserRoleUpdate(BaseModel):
    roles: list[Literal["user", "admin", "super_admin"]]


class NfcPointBase(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    location: str = Field(default="", max_length=255)
    description: str = ""
    is_active: bool = True


class NfcPointCreate(NfcPointBase):
    code: str | None = Field(default=None, max_length=64)


class NfcPointUpdate(NfcPointBase):
    pass


class NfcPointRead(NfcPointBase):
    id: int
    code: str
    checkin_url: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CheckinTaskBase(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    description: str = ""
    repeat_type: Literal["once", "daily", "workday", "weekly"] = "once"
    start_date: date
    end_date: date | None = None
    start_time: time
    end_time: time
    weekdays: list[int] = []
    completion_rule: Literal["any", "all", "at_least"] = "any"
    required_point_count: int | None = Field(default=None, ge=1)
    base_points: int = Field(default=1, ge=0)
    is_active: bool = True
    point_ids: list[int] = []

    @field_validator("weekdays")
    @classmethod
    def validate_weekdays(cls, value: list[int]) -> list[int]:
        invalid = [item for item in value if item < 0 or item > 6]
        if invalid:
            raise ValueError("weekdays must contain integers from 0 to 6")
        return sorted(set(value))


class CheckinTaskCreate(CheckinTaskBase):
    pass


class CheckinTaskUpdate(CheckinTaskBase):
    pass


class CheckinTaskRead(CheckinTaskBase):
    id: int
    points: list[NfcPointRead] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RewardRuleBase(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    rule_type: Literal["streak", "special"]
    task_id: int | None = None
    threshold_days: int | None = Field(default=None, ge=1)
    bonus_points: int = Field(default=0, ge=0)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool = True


class RewardRuleCreate(RewardRuleBase):
    pass


class RewardRuleUpdate(RewardRuleBase):
    pass


class RewardRuleRead(RewardRuleBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnnouncementBase(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    content: str = Field(min_length=1)
    is_published: bool = False


class AnnouncementCreate(AnnouncementBase):
    pass


class AnnouncementUpdate(AnnouncementBase):
    pass


class AnnouncementRead(AnnouncementBase):
    id: int
    published_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CheckinSubmit(BaseModel):
    point_code: str
    signature: str


class CheckinRecordRead(BaseModel):
    id: int
    user_id: int
    task_id: int
    point_id: int
    occurred_at: datetime
    date_key: date
    base_points: int
    bonus_points: int
    total_points: int

    model_config = ConfigDict(from_attributes=True)


class CheckinScanRead(BaseModel):
    id: int
    user_id: int
    task_id: int
    point_id: int
    occurred_at: datetime
    date_key: date

    model_config = ConfigDict(from_attributes=True)


class CheckinResult(BaseModel):
    success: bool
    completed: bool = False
    message: str
    record: CheckinRecordRead | None = None
    awarded_points: int = 0
    total_points: int = 0
    required_point_count: int = 0
    completed_point_count: int = 0
    scanned_point_ids: list[int] = []
    remaining_point_ids: list[int] = []


class PointTransactionRead(BaseModel):
    id: int
    user_id: int
    checkin_record_id: int | None = None
    transaction_type: str
    points: int
    reason: str
    meta: dict[str, Any] = {}
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RankingItem(BaseModel):
    rank: int
    user_id: int
    name: str
    avatar_url: str | None = None
    points: int


class DashboardStats(BaseModel):
    user_count: int
    active_task_count: int
    point_count: int
    today_checkin_count: int
    total_points_issued: int


class FeishuSyncResult(BaseModel):
    synced_users: int
    synced_departments: int
    message: str
