from dataclasses import dataclass
from datetime import date, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    CheckinRecord,
    CheckinScan,
    CheckinTask,
    NfcPoint,
    PointTransaction,
    PointTransactionType,
    RewardRule,
    RewardRuleType,
    User,
)
from app.services.points import verify_point_signature


@dataclass
class CheckinAward:
    record: CheckinRecord | None
    awarded_points: int
    message: str
    completed: bool
    required_point_count: int
    completed_point_count: int
    scanned_point_ids: list[int]
    remaining_point_ids: list[int]


def task_is_active_for_datetime(task: CheckinTask, now: datetime) -> bool:
    current_date = now.date()
    current_time = now.time().replace(tzinfo=None)
    if not task.is_active:
        return False
    if current_date < task.start_date:
        return False
    if task.end_date and current_date > task.end_date:
        return False
    if not (task.start_time <= current_time <= task.end_time):
        return False
    weekday = current_date.weekday()
    if task.repeat_type == "once":
        return current_date == task.start_date
    if task.repeat_type == "daily":
        return True
    if task.repeat_type == "workday":
        return weekday < 5
    if task.repeat_type == "weekly":
        return weekday in (task.weekdays or [])
    return False


def find_available_tasks(db: Session, point: NfcPoint, now: datetime) -> list[CheckinTask]:
    tasks = db.scalars(
        select(CheckinTask)
        .options(selectinload(CheckinTask.points))
        .where(CheckinTask.is_active.is_(True))
        .order_by(CheckinTask.start_time.asc())
    ).all()
    return [task for task in tasks if point.id in [item.id for item in task.points] and task_is_active_for_datetime(task, now)]


def task_point_ids(task: CheckinTask) -> list[int]:
    return [point.id for point in task.points]


def required_point_count(task: CheckinTask) -> int:
    point_count = len(task.points)
    if point_count <= 0:
        return 0
    if task.completion_rule == "all":
        return point_count
    if task.completion_rule == "at_least":
        configured = task.required_point_count or point_count
        return max(1, min(configured, point_count))
    return 1


def completed_record_id(db: Session, user_id: int, task_id: int, today: date) -> int | None:
    return db.scalar(
        select(CheckinRecord.id).where(
            CheckinRecord.user_id == user_id,
            CheckinRecord.task_id == task_id,
            CheckinRecord.date_key == today,
        )
    )


def select_incomplete_task(
    db: Session,
    *,
    user_id: int,
    tasks: list[CheckinTask],
    today: date,
) -> CheckinTask | None:
    for task in tasks:
        if completed_record_id(db, user_id, task.id, today) is None:
            return task
    return None


def scanned_point_ids(db: Session, user_id: int, task_id: int, today: date) -> list[int]:
    return list(
        db.scalars(
            select(CheckinScan.point_id)
            .where(
                CheckinScan.user_id == user_id,
                CheckinScan.task_id == task_id,
                CheckinScan.date_key == today,
            )
            .order_by(CheckinScan.occurred_at.asc(), CheckinScan.id.asc())
        ).all()
    )


def record_point_scan(
    db: Session,
    *,
    user: User,
    task: CheckinTask,
    point: NfcPoint,
    today: date,
    now: datetime,
) -> bool:
    exists = db.scalar(
        select(CheckinScan.id).where(
            CheckinScan.user_id == user.id,
            CheckinScan.task_id == task.id,
            CheckinScan.point_id == point.id,
            CheckinScan.date_key == today,
        )
    )
    if exists:
        return False
    db.add(
        CheckinScan(
            user_id=user.id,
            task_id=task.id,
            point_id=point.id,
            occurred_at=now,
            date_key=today,
        )
    )
    db.flush()
    return True


def calculate_streak_days(db: Session, user_id: int, task_id: int, today: date) -> int:
    dates = db.scalars(
        select(CheckinRecord.date_key)
        .where(
            CheckinRecord.user_id == user_id,
            CheckinRecord.task_id == task_id,
            CheckinRecord.date_key <= today,
        )
        .order_by(CheckinRecord.date_key.desc())
    ).all()
    streak = 0
    expected = today
    for record_date in dates:
        if record_date == expected:
            streak += 1
            expected = date.fromordinal(expected.toordinal() - 1)
        elif record_date < expected:
            break
    return streak


def rule_is_effective(rule: RewardRule, now: datetime, task_id: int) -> bool:
    if not rule.is_active:
        return False
    if rule.task_id is not None and rule.task_id != task_id:
        return False
    if rule.starts_at and now < rule.starts_at:
        return False
    if rule.ends_at and now > rule.ends_at:
        return False
    return True


def create_transaction(
    db: Session,
    *,
    user: User,
    record: CheckinRecord,
    transaction_type: str,
    points: int,
    reason: str,
    meta: dict | None = None,
) -> PointTransaction:
    transaction = PointTransaction(
        user_id=user.id,
        checkin_record=record,
        transaction_type=transaction_type,
        points=points,
        reason=reason,
        meta=meta or {},
    )
    user.total_points += points
    db.add(transaction)
    return transaction


def submit_checkin(
    db: Session,
    *,
    user: User,
    point_code: str,
    signature: str,
    now: datetime,
) -> CheckinAward:
    point = db.scalar(select(NfcPoint).where(NfcPoint.code == point_code))
    if point is None or not point.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="NFC point not found")
    if not verify_point_signature(point, signature):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid NFC signature")

    available_tasks = find_available_tasks(db, point, now)
    if not available_tasks:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active task for point")

    today = now.date()
    task = select_incomplete_task(db, user_id=user.id, tasks=available_tasks, today=today)
    if task is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already checked in today")

    record_point_scan(db, user=user, task=task, point=point, today=today, now=now)
    scanned_ids = scanned_point_ids(db, user.id, task.id, today)
    target_count = required_point_count(task)
    all_point_ids = task_point_ids(task)
    remaining_ids = [point_id for point_id in all_point_ids if point_id not in scanned_ids]
    if target_count <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task has no NFC point")

    completed_count = min(len(scanned_ids), target_count)
    if len(scanned_ids) < target_count:
        remaining_count = target_count - len(scanned_ids)
        return CheckinAward(
            record=None,
            awarded_points=0,
            message=f"点位已记录，还需完成 {remaining_count} 个点位",
            completed=False,
            required_point_count=target_count,
            completed_point_count=completed_count,
            scanned_point_ids=scanned_ids,
            remaining_point_ids=remaining_ids,
        )

    record = CheckinRecord(
        user_id=user.id,
        task_id=task.id,
        point_id=point.id,
        occurred_at=now,
        date_key=today,
        base_points=task.base_points,
        bonus_points=0,
        total_points=task.base_points,
    )
    db.add(record)
    db.flush()

    if task.base_points:
        create_transaction(
            db,
            user=user,
            record=record,
            transaction_type=PointTransactionType.checkin.value,
            points=task.base_points,
            reason=f"Task check-in: {task.title}",
        )

    bonus_points = 0
    rules = db.scalars(select(RewardRule).where(RewardRule.is_active.is_(True))).all()
    streak = calculate_streak_days(db, user.id, task.id, today)
    for rule in rules:
        if not rule_is_effective(rule, now, task.id):
            continue
        if rule.rule_type == RewardRuleType.special.value:
            bonus_points += rule.bonus_points
            create_transaction(
                db,
                user=user,
                record=record,
                transaction_type=PointTransactionType.special_bonus.value,
                points=rule.bonus_points,
                reason=f"Special reward: {rule.name}",
                meta={"rule_id": rule.id},
            )
        elif (
            rule.rule_type == RewardRuleType.streak.value
            and rule.threshold_days
            and streak >= rule.threshold_days
            and streak % rule.threshold_days == 0
        ):
            bonus_points += rule.bonus_points
            create_transaction(
                db,
                user=user,
                record=record,
                transaction_type=PointTransactionType.streak_bonus.value,
                points=rule.bonus_points,
                reason=f"{streak}-day streak reward: {rule.name}",
                meta={"rule_id": rule.id, "streak_days": streak},
            )

    record.bonus_points = bonus_points
    record.total_points = task.base_points + bonus_points
    db.flush()
    return CheckinAward(
        record=record,
        awarded_points=record.total_points,
        message=f"任务完成，+{record.total_points} 积分",
        completed=True,
        required_point_count=target_count,
        completed_point_count=completed_count,
        scanned_point_ids=scanned_ids,
        remaining_point_ids=[] if task.completion_rule == "at_least" else remaining_ids,
    )


def total_points_issued(db: Session) -> int:
    return db.scalar(select(func.coalesce(func.sum(PointTransaction.points), 0))) or 0
