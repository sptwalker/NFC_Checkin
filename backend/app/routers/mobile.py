from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import business_now
from app.database import get_db
from app.deps import get_current_user
from app.models import Announcement, CheckinRecord, CheckinTask, PointTransaction, User
from app.schemas import (
    AnnouncementRead,
    CheckinResult,
    CheckinSubmit,
    CheckinTaskRead,
    PointTransactionRead,
    RankingItem,
)
from app.services.checkin import submit_checkin, task_is_active_for_datetime

router = APIRouter(prefix="/api/mobile", tags=["mobile"], dependencies=[Depends(get_current_user)])


@router.get("/tasks/today", response_model=list[CheckinTaskRead])
def today_tasks(db: Session = Depends(get_db)) -> list[CheckinTask]:
    now = business_now()
    tasks = db.scalars(
        select(CheckinTask).options(selectinload(CheckinTask.points)).where(CheckinTask.is_active.is_(True))
    ).all()
    return [task for task in tasks if task_is_active_for_datetime(task, now)]


@router.post("/checkins/submit", response_model=CheckinResult)
def submit_mobile_checkin(
    payload: CheckinSubmit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckinResult:
    award = submit_checkin(
        db,
        user=user,
        point_code=payload.point_code,
        signature=payload.signature,
        now=business_now(),
    )
    db.commit()
    if award.record is not None:
        db.refresh(award.record)
    db.refresh(user)
    return CheckinResult(
        success=True,
        completed=award.completed,
        message=award.message,
        record=award.record,
        awarded_points=award.awarded_points,
        total_points=user.total_points,
        required_point_count=award.required_point_count,
        completed_point_count=award.completed_point_count,
        scanned_point_ids=award.scanned_point_ids,
        remaining_point_ids=award.remaining_point_ids,
    )


@router.get("/points/me", response_model=list[PointTransactionRead])
def my_point_transactions(
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PointTransaction]:
    return list(
        db.scalars(
            select(PointTransaction)
            .where(PointTransaction.user_id == user.id)
            .order_by(PointTransaction.created_at.desc())
            .limit(limit)
        ).all()
    )


def range_start(range_name: str) -> date | None:
    today = business_now().date()
    if range_name == "daily":
        return today
    if range_name == "weekly":
        return today - timedelta(days=today.weekday())
    if range_name == "monthly":
        return today.replace(day=1)
    return None


@router.get("/rankings", response_model=list[RankingItem])
def rankings(
    range: str = Query(default="total", pattern="^(daily|weekly|monthly|total)$"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[RankingItem]:
    start = range_start(range)
    if start is None:
        users = db.scalars(select(User).order_by(User.total_points.desc(), User.id.asc()).limit(limit)).all()
        return [
            RankingItem(rank=index + 1, user_id=user.id, name=user.name, avatar_url=user.avatar_url, points=user.total_points)
            for index, user in enumerate(users)
        ]
    rows = db.execute(
        select(User.id, User.name, User.avatar_url, func.coalesce(func.sum(PointTransaction.points), 0).label("points"))
        .join(PointTransaction, PointTransaction.user_id == User.id)
        .where(func.date(PointTransaction.created_at) >= start)
        .group_by(User.id)
        .order_by(func.coalesce(func.sum(PointTransaction.points), 0).desc(), User.id.asc())
        .limit(limit)
    ).all()
    return [
        RankingItem(rank=index + 1, user_id=row.id, name=row.name, avatar_url=row.avatar_url, points=row.points)
        for index, row in enumerate(rows)
    ]


@router.get("/announcements", response_model=list[AnnouncementRead])
def published_announcements(db: Session = Depends(get_db)) -> list[Announcement]:
    return list(
        db.scalars(
            select(Announcement)
            .where(Announcement.is_published.is_(True))
            .order_by(Announcement.published_at.desc().nullslast(), Announcement.created_at.desc())
        ).all()
    )


@router.get("/checkins/me", response_model=list[dict])
def my_checkins(
    limit: int = Query(default=30, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.execute(
        select(CheckinRecord, CheckinTask.title)
        .join(CheckinTask, CheckinTask.id == CheckinRecord.task_id)
        .where(CheckinRecord.user_id == user.id)
        .order_by(CheckinRecord.occurred_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": record.id,
            "task_title": title,
            "occurred_at": record.occurred_at,
            "total_points": record.total_points,
        }
        for record, title in rows
    ]
