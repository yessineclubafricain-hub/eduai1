"""
app/core/activity.py
Logs user activity for streak tracking and analytics.
Call log_activity() at the end of any meaningful user action.
"""

from datetime import datetime, date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.models import ActivityLog


async def log_activity(
    db:        AsyncSession,
    user_id:   str,
    activity:  str,
    course_id: str | None = None,
) -> None:
    """
    Log a user activity. Call this after: upload, summary, qcm, exam, attempt.
    Activities are deduplicated per day per type to avoid spam.
    """
    # Check if this activity type was already logged today
    today_start = datetime.combine(date.today(), datetime.min.time())
    existing = await db.execute(
        select(ActivityLog).where(
            ActivityLog.user_id   == user_id,
            ActivityLog.activity  == activity,
            ActivityLog.created_at >= today_start,
        )
    )
    if existing.scalar_one_or_none():
        return  # Already logged today

    log = ActivityLog(
        user_id   = user_id,
        activity  = activity,
        course_id = course_id,
    )
    db.add(log)
    # No commit here — caller's session will commit


def calculate_streak(activity_dates: list[date]) -> dict:
    """
    Calculate current and longest streak from a list of active dates.

    Args:
        activity_dates: List of dates the user was active (deduplicated).

    Returns:
        { current_streak, longest_streak, last_active }
    """
    if not activity_dates:
        return {"current_streak": 0, "longest_streak": 0, "last_active": None}

    # Deduplicate and sort descending
    unique_dates = sorted(set(activity_dates), reverse=True)
    today        = date.today()
    yesterday    = today - timedelta(days=1)

    # Current streak — must include today or yesterday to be active
    current = 0
    if unique_dates[0] in (today, yesterday):
        current      = 1
        expected     = unique_dates[0] - timedelta(days=1)
        for d in unique_dates[1:]:
            if d == expected:
                current  += 1
                expected  -= timedelta(days=1)
            else:
                break

    # Longest streak
    longest  = 1
    running  = 1
    for i in range(1, len(unique_dates)):
        if (unique_dates[i-1] - unique_dates[i]).days == 1:
            running += 1
            longest  = max(longest, running)
        else:
            running = 1

    return {
        "current_streak":  current,
        "longest_streak":  longest,
        "last_active":     unique_dates[0].isoformat() if unique_dates else None,
    }


async def get_activity_grid(db: AsyncSession, user_id: str) -> list[dict]:
    """
    Return daily activity counts for the last 365 days.
    Used to render the GitHub-style activity grid.
    """
    since = datetime.combine(date.today() - timedelta(days=364), datetime.min.time())

    result = await db.execute(
        select(
            func.date_trunc('day', ActivityLog.created_at).label("day"),
            func.count(ActivityLog.id).label("count"),
        )
        .where(ActivityLog.user_id == user_id, ActivityLog.created_at >= since)
        .group_by("day")
        .order_by("day")
    )

    return [
        {"date": str(row.day.date()), "count": row.count}
        for row in result.all()
    ]