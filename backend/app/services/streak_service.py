"""Two Strictly Independent Streak Services:
1. Skill Assessment Streak (activity_type = 'assessment')
2. Project Submission Streak (activity_type = 'project')

NEVER computes, stores, or returns an Overall Learning Streak or Combined Streak.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Literal, Optional, Set

from app.database import utc_now_iso
from app.db_repo import repo

StreakType = Literal["assessment", "project"]
MILESTONE_DAYS = [3, 7, 15, 30, 60]
WEEKDAY_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _to_local_date(timestamp_iso: str, tz_offset_minutes: int = 0) -> date:
    """Converts an ISO-8601 timestamp into the student's calendar date applying bounded tz_offset_minutes."""
    offset_delta = timedelta(minutes=max(-840, min(840, int(tz_offset_minutes))))
    try:
        dt = datetime.fromisoformat(timestamp_iso.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        utc_dt = dt.astimezone(timezone.utc)
        return (utc_dt + offset_delta).date()
    except Exception:
        return (datetime.now(timezone.utc) + offset_delta).date()


def _today_for_offset(tz_offset_minutes: int = 0, reference_now: Optional[datetime] = None) -> date:
    offset_delta = timedelta(minutes=max(-840, min(840, int(tz_offset_minutes))))
    base = reference_now or datetime.now(timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=timezone.utc)
    return (base.astimezone(timezone.utc) + offset_delta).date()


def compute_independent_streak_metrics(
    activities: List[Dict[str, Any]],
    persisted_milestones: List[Dict[str, Any]],
    streak_type: StreakType,
    tz_offset_minutes: int = 0,
    reference_date: Optional[date] = None,
) -> Dict[str, Any]:
    """Deterministically calculates current streak, longest streak, total active days,
    weekly calendar, and independent milestones for ONE streak_type only.
    Multiple activities on the same calendar day strictly count as 1 active day.
    """
    today = reference_date or _today_for_offset(tz_offset_minutes)

    unique_days: Set[date] = set()
    for act in activities:
        ts = act.get("occurred_at") or ""
        if ts:
            unique_days.add(_to_local_date(ts, tz_offset_minutes))
        elif act.get("activity_date"):
            try:
                unique_days.add(date.fromisoformat(str(act["activity_date"])[:10]))
            except Exception:
                pass

    sorted_days = sorted(unique_days)
    total_active_days = len(sorted_days)

    # Longest streak across all historical active dates
    longest_streak = 0
    run = 0
    prev_day: Optional[date] = None
    for d in sorted_days:
        if prev_day is not None and (d - prev_day).days == 1:
            run += 1
        else:
            run = 1
        if run > longest_streak:
            longest_streak = run
        prev_day = d

    # Current streak: active today keeps/extends streak; active yesterday keeps streak alive awaiting today;
    # missing both today and yesterday means current streak is 0 (broken).
    current_streak = 0
    if today in unique_days:
        cursor = today
        while cursor in unique_days:
            current_streak += 1
            cursor -= timedelta(days=1)
    elif (today - timedelta(days=1)) in unique_days:
        cursor = today - timedelta(days=1)
        while cursor in unique_days:
            current_streak += 1
            cursor -= timedelta(days=1)

    # Weekly 7-day calendar ending on `today`
    weekly_calendar = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        weekly_calendar.append(
            {
                "date": d.isoformat(),
                "day_label": WEEKDAY_SHORT[d.weekday()],
                "active": d in unique_days,
                "is_today": d == today,
            }
        )

    earned_map = {int(m["milestone_days"]): m for m in persisted_milestones}
    milestones = [
        {
            "days": m_days,
            "earned": m_days in earned_map,
            "awarded_at": earned_map[m_days]["awarded_at"] if m_days in earned_map else None,
        }
        for m_days in MILESTONE_DAYS
    ]
    next_milestone = next((m_days for m_days in MILESTONE_DAYS if m_days not in earned_map), None)

    return {
        "streak_type": streak_type,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_active_days": total_active_days,
        "active_today": today in unique_days,
        "weekly_calendar": weekly_calendar,
        "milestones": milestones,
        "earned_milestones": [m for m in milestones if m["earned"]],
        "next_milestone_days": next_milestone,
        "activity_history": [
            {
                "id": act["id"],
                "related_record_id": act["related_record_id"],
                "activity_date": _to_local_date(act["occurred_at"], tz_offset_minutes).isoformat()
                if act.get("occurred_at")
                else act.get("activity_date"),
                "occurred_at": act.get("occurred_at"),
            }
            for act in activities[:30]
        ],
    }


def _sync_milestones_for_streak(
    student_id: str,
    streak_type: StreakType,
    longest_streak: int,
    persisted_milestones: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Persists newly reached milestones independently without removing previously earned ones."""
    existing_days = {int(m["milestone_days"]) for m in persisted_milestones}
    updated = list(persisted_milestones)
    for m_days in MILESTONE_DAYS:
        if longest_streak >= m_days and m_days not in existing_days:
            saved = repo.award_streak_milestone(student_id, streak_type, m_days)
            if saved:
                updated.append(saved)
                existing_days.add(m_days)
    return updated


def record_independent_streak_activity(
    student_id: str,
    streak_type: StreakType,
    related_record_id: str,
    occurred_at: Optional[str] = None,
    tz_offset_minutes: int = 0,
) -> Dict[str, Any]:
    """Records a single qualifying activity for ONE streak_type and awards milestones only for that streak_type."""
    ts = occurred_at or utc_now_iso()
    act_date = _to_local_date(ts, tz_offset_minutes).isoformat()
    repo.record_streak_activity(
        student_id=student_id,
        activity_type=streak_type,
        related_record_id=str(related_record_id),
        activity_date=act_date,
        occurred_at=ts,
    )
    activities = repo.list_streak_activities(student_id, streak_type)
    persisted = repo.list_streak_milestones(student_id, streak_type)
    ref_day = _to_local_date(ts, tz_offset_minutes)
    summary = compute_independent_streak_metrics(
        activities, persisted, streak_type, tz_offset_minutes=tz_offset_minutes, reference_date=ref_day
    )
    persisted = _sync_milestones_for_streak(student_id, streak_type, summary["longest_streak"], persisted)
    return compute_independent_streak_metrics(
        activities, persisted, streak_type, tz_offset_minutes=tz_offset_minutes, reference_date=ref_day
    )


def record_assessment_activity(
    student_id: str,
    related_record_id: str,
    occurred_at: Optional[str] = None,
    tz_offset_minutes: int = 0,
) -> Dict[str, Any]:
    return record_independent_streak_activity(
        student_id=student_id,
        streak_type="assessment",
        related_record_id=related_record_id,
        occurred_at=occurred_at,
        tz_offset_minutes=tz_offset_minutes,
    )


def record_project_activity(
    student_id: str,
    related_record_id: str,
    occurred_at: Optional[str] = None,
    tz_offset_minutes: int = 0,
) -> Dict[str, Any]:
    return record_independent_streak_activity(
        student_id=student_id,
        streak_type="project",
        related_record_id=related_record_id,
        occurred_at=occurred_at,
        tz_offset_minutes=tz_offset_minutes,
    )


def get_independent_streak(
    student_id: str,
    streak_type: StreakType,
    tz_offset_minutes: int = 0,
    reference_date: Optional[date] = None,
) -> Dict[str, Any]:
    activities = repo.list_streak_activities(student_id, streak_type)
    persisted = repo.list_streak_milestones(student_id, streak_type)
    summary = compute_independent_streak_metrics(
        activities, persisted, streak_type, tz_offset_minutes=tz_offset_minutes, reference_date=reference_date
    )
    updated_persisted = _sync_milestones_for_streak(student_id, streak_type, summary["longest_streak"], persisted)
    if len(updated_persisted) != len(persisted):
        summary = compute_independent_streak_metrics(
            activities, updated_persisted, streak_type, tz_offset_minutes=tz_offset_minutes, reference_date=reference_date
        )
    return summary
