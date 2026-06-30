"""
app/api/results.py
POST /api/attempts/{id}/submit  — submit answers → trigger AI correction
GET  /api/results/{id}          — get full correction result
GET  /api/results/history       — student's past attempts
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import User, Quiz, Question, Attempt, Answer, Result, Course
from app.schemas.schemas import SubmitAnswersRequest, CorrectionResponse, ResultSummary
from app.core.security import get_current_user
from app.services.rag_service import correct_attempt
from app.core.activity import log_activity

router = APIRouter(tags=["Results"])


@router.post("/api/attempts/{attempt_id}/submit", response_model=CorrectionResponse)
async def submit_answers(
    attempt_id: str,
    body:       SubmitAnswersRequest,
    db:         AsyncSession = Depends(get_db),
    user:       User         = Depends(get_current_user),
):
    # Load attempt
    result  = await db.execute(
        select(Attempt).where(Attempt.id == attempt_id, Attempt.user_id == user.id)
    )
    attempt = result.scalar_one_or_none()
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status == "submitted":
        raise HTTPException(status_code=400, detail="Attempt already submitted")

    # Load questions
    q_result  = await db.execute(
        select(Question).where(Question.quiz_id == attempt.quiz_id).order_by(Question.order_index)
    )
    questions = q_result.scalars().all()

    # Load course_id via quiz
    quiz_result = await db.execute(select(Quiz).where(Quiz.id == attempt.quiz_id))
    quiz        = quiz_result.scalar_one()

    # Build dicts for rag_service
    questions_dicts = [
        {
            "id":             q.id,
            "type":           q.type,
            "question":       q.question_text,
            "options":        q.options,
            "correct_answer": q.correct_answer,
            "expected_answer":q.correct_answer,
            "points":         q.points,
        }
        for q in questions
    ]
    answers_dicts = [
        {"question_id": a.question_id, "answer": a.answer}
        for a in body.answers
    ]

    # Run AI correction
    correction = await correct_attempt(
        course_id       = quiz.course_id,
        questions       = questions_dicts,
        student_answers = answers_dicts,
    )

    # Save answers to DB
    for ans in body.answers:
        pq = next((p for p in correction["per_question"] if p["question_id"] == ans.question_id), None)
        db.add(Answer(
            attempt_id     = attempt_id,
            question_id    = ans.question_id,
            student_answer = ans.answer,
            is_correct     = pq["correct"]     if pq else None,
            score_given    = pq["score_given"] if pq else None,
            explanation    = pq["explanation"] if pq else None,
        ))

    # Save result
    db_result = Result(
        attempt_id       = attempt_id,
        total_score      = correction["raw_score"],
        score_out_of_20  = correction["score"],
        weak_points      = correction["weak_points"],
        overall_feedback = correction["overall_feedback"],
        encouragement    = correction["encouragement"],
    )
    db.add(db_result)

    # Mark attempt submitted
    attempt.status       = "submitted"
    attempt.submitted_at = datetime.utcnow()
    await log_activity(db, user.id, 'attempt')

    await db.commit()
    await db.refresh(db_result)

    return CorrectionResponse(
        attempt_id       = attempt_id,
        score            = correction["score"],
        raw_score        = correction["raw_score"],
        total_points     = correction["total_points"],
        per_question     = correction["per_question"],
        weak_points      = correction["weak_points"],
        overall_feedback = correction["overall_feedback"],
        encouragement    = correction["encouragement"],
    )


@router.get("/api/results/{result_id}", response_model=ResultSummary)
async def get_result(
    result_id: str,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    result = await db.execute(
        select(Result)
        .join(Attempt)
        .where(Result.id == result_id, Attempt.user_id == user.id)
    )
    db_result = result.scalar_one_or_none()
    if not db_result:
        raise HTTPException(status_code=404, detail="Result not found")
    return db_result


@router.get("/api/results/history", response_model=list[ResultSummary])
async def get_history(
    db:   AsyncSession = Depends(get_db),
    user: User         = Depends(get_current_user),
):
    result = await db.execute(
        select(Result)
        .join(Attempt)
        .where(Attempt.user_id == user.id)
        .order_by(Result.created_at.desc())
    )
    return result.scalars().all()