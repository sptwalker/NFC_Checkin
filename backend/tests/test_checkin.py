from datetime import date, datetime, time, timezone

import pytest
from fastapi import HTTPException

from app.models import CheckinRecord, CheckinTask, NfcPoint, RewardRule, User
from app.services.checkin import submit_checkin, task_is_active_for_datetime
from app.services.points import generate_point_secret, sign_point


def create_user_point_task(db):
    user = User(feishu_open_id="u_open", feishu_user_id="u", name="Tester")
    point = NfcPoint(
        code="POINT001",
        name="Front Door",
        location="1F",
        signature_secret=generate_point_secret(),
        is_active=True,
    )
    task = CheckinTask(
        title="Daily check-in",
        repeat_type="daily",
        start_date=date(2026, 1, 1),
        end_date=None,
        start_time=time(8, 0, 0),
        end_time=time(23, 0, 0),
        weekdays=[],
        base_points=10,
        is_active=True,
        points=[point],
    )
    db.add_all([user, point, task])
    db.commit()
    return user, point, task


def test_task_active_for_daily_window(db):
    _, _, task = create_user_point_task(db)
    assert task_is_active_for_datetime(task, datetime(2026, 6, 14, 9, 0, tzinfo=timezone.utc))
    assert not task_is_active_for_datetime(task, datetime(2026, 6, 14, 7, 0, tzinfo=timezone.utc))


def test_submit_checkin_awards_base_and_special_points(db):
    user, point, task = create_user_point_task(db)
    db.add(
        RewardRule(
            name="Special day",
            rule_type="special",
            task_id=task.id,
            bonus_points=3,
            is_active=True,
        )
    )
    db.commit()

    award = submit_checkin(
        db,
        user=user,
        point_code=point.code,
        signature=sign_point(point),
        now=datetime(2026, 6, 14, 9, 0, tzinfo=timezone.utc),
    )
    db.commit()

    assert award.awarded_points == 13
    assert user.total_points == 13
    assert award.record.total_points == 13


def test_duplicate_checkin_is_rejected(db):
    user, point, _ = create_user_point_task(db)
    now = datetime(2026, 6, 14, 9, 0, tzinfo=timezone.utc)
    submit_checkin(db, user=user, point_code=point.code, signature=sign_point(point), now=now)
    db.commit()

    with pytest.raises(HTTPException) as exc:
        submit_checkin(db, user=user, point_code=point.code, signature=sign_point(point), now=now)

    assert exc.value.status_code == 409


def test_invalid_signature_is_rejected(db):
    user, point, _ = create_user_point_task(db)
    with pytest.raises(HTTPException) as exc:
        submit_checkin(
            db,
            user=user,
            point_code=point.code,
            signature="bad",
            now=datetime(2026, 6, 14, 9, 0, tzinfo=timezone.utc),
        )

    assert exc.value.status_code == 400


def test_all_point_rule_records_progress_without_awarding_points(db):
    user = User(feishu_open_id="all_open", feishu_user_id="all", name="All Rule User")
    points = [
        NfcPoint(
            code=f"A{index}",
            name=f"Point A{index}",
            location="1F",
            signature_secret=generate_point_secret(),
            is_active=True,
        )
        for index in range(1, 4)
    ]
    task = CheckinTask(
        title="Noon combo",
        repeat_type="daily",
        completion_rule="all",
        start_date=date(2026, 1, 1),
        end_date=None,
        start_time=time(12, 0, 0),
        end_time=time(13, 0, 0),
        weekdays=[],
        base_points=20,
        is_active=True,
        points=points,
    )
    db.add_all([user, *points, task])
    db.commit()

    award = submit_checkin(
        db,
        user=user,
        point_code=points[0].code,
        signature=sign_point(points[0]),
        now=datetime(2026, 6, 14, 12, 10, tzinfo=timezone.utc),
    )
    db.commit()

    assert not award.completed
    assert award.awarded_points == 0
    assert award.required_point_count == 3
    assert award.completed_point_count == 1
    assert user.total_points == 0
    assert db.query(CheckinRecord).count() == 0


def test_all_point_rule_awards_after_required_combination_is_complete(db):
    user = User(feishu_open_id="combo_open", feishu_user_id="combo", name="Combo User")
    points = [
        NfcPoint(
            code=f"C{index}",
            name=f"Point C{index}",
            location="1F",
            signature_secret=generate_point_secret(),
            is_active=True,
        )
        for index in range(1, 4)
    ]
    task = CheckinTask(
        title="Noon combo complete",
        repeat_type="daily",
        completion_rule="all",
        start_date=date(2026, 1, 1),
        end_date=None,
        start_time=time(12, 0, 0),
        end_time=time(13, 0, 0),
        weekdays=[],
        base_points=20,
        is_active=True,
        points=points,
    )
    db.add_all([user, *points, task])
    db.commit()

    first = submit_checkin(
        db,
        user=user,
        point_code=points[0].code,
        signature=sign_point(points[0]),
        now=datetime(2026, 6, 14, 12, 5, tzinfo=timezone.utc),
    )
    second = submit_checkin(
        db,
        user=user,
        point_code=points[1].code,
        signature=sign_point(points[1]),
        now=datetime(2026, 6, 14, 12, 15, tzinfo=timezone.utc),
    )
    third = submit_checkin(
        db,
        user=user,
        point_code=points[2].code,
        signature=sign_point(points[2]),
        now=datetime(2026, 6, 14, 12, 25, tzinfo=timezone.utc),
    )
    db.commit()

    assert not first.completed
    assert not second.completed
    assert third.completed
    assert third.awarded_points == 20
    assert user.total_points == 20
    assert db.query(CheckinRecord).count() == 1
