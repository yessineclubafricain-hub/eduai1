"""
app/api/users.py
GET /api/users/stats      — aggregated profile + dashboard summary stats
GET /api/users/analytics  — full analytics: score history, streak, course progress
GET /api/users/activity   — activity grid for heatmap
"""

from collections import Counter
from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.models import User, Course, Quiz, Attempt, Result, Question, Summary, ActivityLog
from app.schemas.schemas import ProfileStats, ScorePoint
from app.core.security import get_current_user
from app.core.activity import calculate_streak, get_activity_grid

router = APIRouter(prefix="/api/users", tags=["Users"])


async def _get_results_for_user(user_id: str, db: AsyncSession):
    result = await db.execute(
        select(Result, Attempt)
        .join(Attempt, Result.attempt_id == Attempt.id)
        .where(Attempt.user_id == user_id)
        .order_by(Attempt.submitted_at.desc())
    )
    return result.all()


@router.get("/stats", response_model=ProfileStats)
async def get_stats(
    db:   AsyncSession = Depends(get_db),
    user: User         = Depends(get_current_user),
):
    courses_result = await db.execute(
        select(func.count(Course.id)).where(Course.user_id == user.id)
    )
    total_courses = courses_result.scalar() or 0

    quiz_counts = await db.execute(
        select(Quiz.type, func.count(Quiz.id))
        .join(Course, Quiz.course_id == Course.id)
        .where(Course.user_id == user.id)
        .group_by(Quiz.type)
    )
    counts_by_type = dict(quiz_counts.all())
    total_quizzes  = counts_by_type.get("qcm", 0)
    total_exams    = counts_by_type.get("exam", 0)

    rows           = await _get_results_for_user(user.id, db)
    total_attempts = len(rows)
    scores         = [r.Result.score_out_of_20 for r in rows]
    average_score  = round(sum(scores) / len(scores), 2) if scores else 0.0
    best_score     = round(max(scores), 2) if scores else 0.0

    recent = rows[:10][::-1]
    recent_scores = [
        ScorePoint(date=r.Attempt.submitted_at, score=r.Result.score_out_of_20)
        for r in recent if r.Attempt.submitted_at
    ]

    topic_counter = Counter()
    for r in rows:
        for wp in (r.Result.weak_points or []):
            topic = wp.get("topic") if isinstance(wp, dict) else None
            if topic:
                topic_counter[topic] += 1
    top_weak_topics = [t for t, _ in topic_counter.most_common(5)]

    activity_result = await db.execute(
        select(ActivityLog.created_at).where(ActivityLog.user_id == user.id)
    )
    activity_dates = [r[0].date() for r in activity_result.all()]
    streak_data    = calculate_streak(activity_dates)

    return ProfileStats(
        total_courses   = total_courses,
        total_attempts  = total_attempts,
        average_score   = average_score,
        best_score      = best_score,
        total_quizzes   = total_quizzes,
        total_exams     = total_exams,
        recent_scores   = recent_scores,
        top_weak_topics = top_weak_topics,
        current_streak  = streak_data["current_streak"],
        longest_streak  = streak_data["longest_streak"],
    )


@router.get("/analytics")
async def get_analytics(
    db:   AsyncSession = Depends(get_db),
    user: User         = Depends(get_current_user),
):
    courses_result = await db.execute(
        select(Course).where(Course.user_id == user.id, Course.status == "ready")
        .order_by(Course.created_at.desc())
    )
    courses = courses_result.scalars().all()

    course_analytics = []
    for course in courses:
        attempts_result = await db.execute(
            select(Result, Attempt, Quiz)
            .join(Attempt, Result.attempt_id == Attempt.id)
            .join(Quiz, Attempt.quiz_id == Quiz.id)
            .where(Quiz.course_id == course.id, Attempt.user_id == user.id)
            .order_by(Attempt.submitted_at.asc())
        )
        attempts = attempts_result.all()

        scores = [
            {
                "date":  r.Attempt.submitted_at.isoformat() if r.Attempt.submitted_at else None,
                "score": r.Result.score_out_of_20,
                "type":  r.Quiz.type,
            }
            for r in attempts
        ]

        has_summary = await db.execute(select(Summary).where(Summary.course_id == course.id))
        has_qcm     = await db.execute(select(Quiz).where(Quiz.course_id == course.id, Quiz.type == "qcm"))
        has_exam    = await db.execute(select(Quiz).where(Quiz.course_id == course.id, Quiz.type == "exam"))

        steps_done = sum([
            1 if has_summary.scalar_one_or_none() else 0,
            1 if has_qcm.scalar_one_or_none()     else 0,
            1 if has_exam.scalar_one_or_none()    else 0,
            1 if len(attempts) > 0                else 0,
        ])
        progress_pct = int((steps_done / 4) * 100)
        avg = round(sum(s["score"] for s in scores) / len(scores), 1) if scores else None

        course_analytics.append({
            "id":           course.id,
            "title":        course.title,
            "progress_pct": progress_pct,
            "steps_done":   steps_done,
            "avg_score":    avg,
            "attempts":     len(attempts),
            "scores":       scores,
        })

    activity_result = await db.execute(
        select(ActivityLog.created_at).where(ActivityLog.user_id == user.id)
    )
    activity_dates = [r[0].date() for r in activity_result.all()]
    streak_data    = calculate_streak(activity_dates)
    activity_grid  = await get_activity_grid(db, user.id)

    return {
        "courses":       course_analytics,
        "streak":        streak_data,
        "activity_grid": activity_grid,
    }