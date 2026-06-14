from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import business_now, utc_now
from app.database import get_db
from app.deps import require_admin, require_super_admin
from app.models import (
    AdminAuditLog,
    Announcement,
    CheckinRecord,
    CheckinScan,
    CheckinTask,
    NfcPoint,
    PointTransaction,
    RewardRule,
    Role,
    User,
)
from app.schemas import (
    AnnouncementCreate,
    AnnouncementRead,
    AnnouncementUpdate,
    CheckinRecordRead,
    CheckinScanRead,
    CheckinTaskCreate,
    CheckinTaskRead,
    CheckinTaskUpdate,
    DashboardStats,
    FeishuSyncResult,
    NfcPointCreate,
    NfcPointRead,
    NfcPointUpdate,
    PointTransactionRead,
    RewardRuleCreate,
    RewardRuleRead,
    RewardRuleUpdate,
    UserRead,
    UserRoleUpdate,
)
from app.services.auth import ensure_roles
from app.services.checkin import total_points_issued
from app.services.points import build_mobile_checkin_url, generate_point_code, generate_point_secret

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def audit(db: Session, admin: User, action: str, target_type: str, target_id: str, detail: dict | None = None) -> None:
    db.add(
        AdminAuditLog(
            admin_user_id=admin.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail or {},
        )
    )


def point_to_read(point: NfcPoint) -> NfcPointRead:
    data = NfcPointRead.model_validate(point)
    data.checkin_url = build_mobile_checkin_url(point)
    return data


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)) -> DashboardStats:
    today = business_now().date()
    return DashboardStats(
        user_count=db.scalar(select(func.count(User.id))) or 0,
        active_task_count=db.scalar(
            select(func.count(CheckinTask.id)).where(CheckinTask.is_active.is_(True))
        )
        or 0,
        point_count=db.scalar(select(func.count(NfcPoint.id))) or 0,
        today_checkin_count=db.scalar(
            select(func.count(CheckinRecord.id)).where(CheckinRecord.date_key == today)
        )
        or 0,
        total_points_issued=total_points_issued(db),
    )


@router.get("/users", response_model=list[UserRead])
def list_users(
    q: str | None = None,
    db: Session = Depends(get_db),
) -> list[User]:
    query = select(User).options(selectinload(User.roles)).order_by(User.total_points.desc())
    if q:
        query = query.where(User.name.ilike(f"%{q}%"))
    return list(db.scalars(query).all())


@router.put("/users/{user_id}/roles", response_model=UserRead, dependencies=[Depends(require_super_admin)])
def update_user_roles(
    user_id: int,
    payload: UserRoleUpdate,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> User:
    roles = ensure_roles(db)
    user = db.scalar(select(User).options(selectinload(User.roles)).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.roles = [roles[name] for name in payload.roles]
    audit(db, admin, "update_roles", "user", str(user.id), {"roles": payload.roles})
    db.commit()
    db.refresh(user)
    return user


@router.post("/feishu/sync", response_model=FeishuSyncResult)
def sync_feishu_users() -> FeishuSyncResult:
    return FeishuSyncResult(
        synced_users=0,
        synced_departments=0,
        message="Feishu contact sync hook is ready; configure Feishu credentials to implement tenant sync.",
    )


@router.get("/points", response_model=list[NfcPointRead])
def list_points(db: Session = Depends(get_db)) -> list[NfcPointRead]:
    points = db.scalars(select(NfcPoint).order_by(NfcPoint.created_at.desc())).all()
    return [point_to_read(point) for point in points]


@router.post("/points", response_model=NfcPointRead, status_code=status.HTTP_201_CREATED)
def create_point(
    payload: NfcPointCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> NfcPointRead:
    point = NfcPoint(
        code=payload.code or generate_point_code(),
        name=payload.name,
        location=payload.location,
        description=payload.description,
        signature_secret=generate_point_secret(),
        is_active=payload.is_active,
    )
    db.add(point)
    db.flush()
    audit(db, admin, "create", "nfc_point", str(point.id), {"code": point.code})
    db.commit()
    db.refresh(point)
    return point_to_read(point)


@router.put("/points/{point_id}", response_model=NfcPointRead)
def update_point(
    point_id: int,
    payload: NfcPointUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> NfcPointRead:
    point = db.get(NfcPoint, point_id)
    if point is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Point not found")
    point.name = payload.name
    point.location = payload.location
    point.description = payload.description
    point.is_active = payload.is_active
    audit(db, admin, "update", "nfc_point", str(point.id))
    db.commit()
    db.refresh(point)
    return point_to_read(point)


@router.delete("/points/{point_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_point(
    point_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    point = db.get(NfcPoint, point_id)
    if point is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Point not found")
    audit(db, admin, "delete", "nfc_point", str(point.id))
    db.delete(point)
    db.commit()


def apply_task_payload(db: Session, task: CheckinTask, payload: CheckinTaskCreate | CheckinTaskUpdate) -> None:
    task.title = payload.title
    task.description = payload.description
    task.repeat_type = payload.repeat_type
    task.start_date = payload.start_date
    task.end_date = payload.end_date
    task.start_time = payload.start_time
    task.end_time = payload.end_time
    task.weekdays = payload.weekdays
    task.completion_rule = payload.completion_rule
    task.required_point_count = payload.required_point_count
    task.base_points = payload.base_points
    task.is_active = payload.is_active
    if payload.point_ids:
        points = db.scalars(select(NfcPoint).where(NfcPoint.id.in_(payload.point_ids))).all()
        task.points = list(points)
    else:
        task.points = []


@router.get("/tasks", response_model=list[CheckinTaskRead])
def list_tasks(db: Session = Depends(get_db)) -> list[CheckinTask]:
    return list(
        db.scalars(
            select(CheckinTask).options(selectinload(CheckinTask.points)).order_by(CheckinTask.created_at.desc())
        ).all()
    )


@router.post("/tasks", response_model=CheckinTaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: CheckinTaskCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CheckinTask:
    task = CheckinTask(
        title=payload.title,
        start_date=payload.start_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    apply_task_payload(db, task, payload)
    db.add(task)
    db.flush()
    audit(db, admin, "create", "checkin_task", str(task.id))
    db.commit()
    return db.scalar(
        select(CheckinTask).options(selectinload(CheckinTask.points)).where(CheckinTask.id == task.id)
    )


@router.put("/tasks/{task_id}", response_model=CheckinTaskRead)
def update_task(
    task_id: int,
    payload: CheckinTaskUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> CheckinTask:
    task = db.scalar(select(CheckinTask).options(selectinload(CheckinTask.points)).where(CheckinTask.id == task_id))
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    apply_task_payload(db, task, payload)
    audit(db, admin, "update", "checkin_task", str(task.id))
    db.commit()
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    task = db.get(CheckinTask, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    audit(db, admin, "delete", "checkin_task", str(task.id))
    db.delete(task)
    db.commit()


@router.get("/reward-rules", response_model=list[RewardRuleRead])
def list_reward_rules(db: Session = Depends(get_db)) -> list[RewardRule]:
    return list(db.scalars(select(RewardRule).order_by(RewardRule.created_at.desc())).all())


@router.post("/reward-rules", response_model=RewardRuleRead, status_code=status.HTTP_201_CREATED)
def create_reward_rule(
    payload: RewardRuleCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RewardRule:
    rule = RewardRule(**payload.model_dump())
    db.add(rule)
    db.flush()
    audit(db, admin, "create", "reward_rule", str(rule.id))
    db.commit()
    return rule


@router.put("/reward-rules/{rule_id}", response_model=RewardRuleRead)
def update_reward_rule(
    rule_id: int,
    payload: RewardRuleUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RewardRule:
    rule = db.get(RewardRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reward rule not found")
    for key, value in payload.model_dump().items():
        setattr(rule, key, value)
    audit(db, admin, "update", "reward_rule", str(rule.id))
    db.commit()
    return rule


@router.delete("/reward-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reward_rule(
    rule_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    rule = db.get(RewardRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reward rule not found")
    audit(db, admin, "delete", "reward_rule", str(rule.id))
    db.delete(rule)
    db.commit()


@router.get("/announcements", response_model=list[AnnouncementRead])
def list_announcements(db: Session = Depends(get_db)) -> list[Announcement]:
    return list(db.scalars(select(Announcement).order_by(Announcement.created_at.desc())).all())


@router.post("/announcements", response_model=AnnouncementRead, status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: AnnouncementCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Announcement:
    announcement = Announcement(**payload.model_dump())
    if announcement.is_published:
        announcement.published_at = utc_now()
    db.add(announcement)
    db.flush()
    audit(db, admin, "create", "announcement", str(announcement.id))
    db.commit()
    return announcement


@router.put("/announcements/{announcement_id}", response_model=AnnouncementRead)
def update_announcement(
    announcement_id: int,
    payload: AnnouncementUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Announcement:
    announcement = db.get(Announcement, announcement_id)
    if announcement is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")
    was_published = announcement.is_published
    announcement.title = payload.title
    announcement.content = payload.content
    announcement.is_published = payload.is_published
    if payload.is_published and not was_published:
        announcement.published_at = utc_now()
    audit(db, admin, "update", "announcement", str(announcement.id))
    db.commit()
    return announcement


@router.delete("/announcements/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_announcement(
    announcement_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    announcement = db.get(Announcement, announcement_id)
    if announcement is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")
    audit(db, admin, "delete", "announcement", str(announcement.id))
    db.delete(announcement)
    db.commit()


@router.get("/checkins", response_model=list[CheckinRecordRead])
def list_checkins(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[CheckinRecord]:
    return list(db.scalars(select(CheckinRecord).order_by(CheckinRecord.occurred_at.desc()).limit(limit)).all())


@router.get("/checkin-scans", response_model=list[CheckinScanRead])
def list_checkin_scans(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[CheckinScan]:
    return list(db.scalars(select(CheckinScan).order_by(CheckinScan.occurred_at.desc()).limit(limit)).all())


@router.get("/point-transactions", response_model=list[PointTransactionRead])
def list_transactions(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[PointTransaction]:
    return list(
        db.scalars(select(PointTransaction).order_by(PointTransaction.created_at.desc()).limit(limit)).all()
    )
