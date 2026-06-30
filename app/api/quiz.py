"""
app/api/quiz.py
POST /api/courses/{id}/qcm   — generate MCQ quiz
POST /api/courses/{id}/exam  — generate full exam
GET  /api/quizzes/{id}       — fetch quiz with questions
POST /api/quizzes/{id}/start — start an attempt
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import User, Course, Quiz, Question, Attempt
from app.schemas.schemas import (
    GenerateQCMRequest, GenerateExamRequest,
    QuizResponse, QuestionResponse,
)
from app.core.security import get_current_user
from app.services.rag_service import generate_qcm, generate_exam

router = APIRouter(tags=["Quiz"])


# ── Generate QCM ───────────────────────────────────────────────────────────────

@router.post("/api/courses/{course_id}/qcm", response_model=QuizResponse, status_code=201)
async def create_qcm(
    course_id: str,
    body:      GenerateQCMRequest,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    course = await _get_ready_course(course_id, user.id, db)

    # Generate questions via RAG + LLM
    questions_data = await generate_qcm(
        course_id   = course_id,
        n_questions = body.n_questions,
        difficulty  = body.difficulty,
    )

    # Save quiz to DB
    quiz = Quiz(
        course_id    = course_id,
        type         = "qcm",
        difficulty   = body.difficulty,
        total_points = len(questions_data) * 2,
    )
    db.add(quiz)
    await db.flush()  # get quiz.id before adding questions

    for i, q in enumerate(questions_data):
        question = Question(
            quiz_id        = quiz.id,
            order_index    = i,
            type           = "mcq",
            question_text  = q["question"],
            options        = q.get("options"),
            correct_answer = q["correct_answer"],
            explanation    = q.get("explanation"),
            points         = 2,
        )
        db.add(question)

    await db.commit()
    await db.refresh(quiz)
    return await _build_quiz_response(quiz, db)


# ── Generate Exam ──────────────────────────────────────────────────────────────

@router.post("/api/courses/{course_id}/exam", response_model=QuizResponse, status_code=201)
async def create_exam(
    course_id: str,
    body:      GenerateExamRequest,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    await _get_ready_course(course_id, user.id, db)

    exam_data = await generate_exam(
        course_id  = course_id,
        n_mcq      = body.n_mcq,
        n_open     = body.n_open,
        difficulty = body.difficulty,
        duration   = body.duration,
    )

    quiz = Quiz(
        course_id    = course_id,
        type         = "exam",
        difficulty   = body.difficulty,
        total_points = exam_data.get("total_points", 20),
    )
    db.add(quiz)
    await db.flush()

    order = 0
    for section in exam_data.get("sections", []):
        for q in section.get("questions", []):
            question = Question(
                quiz_id        = quiz.id,
                order_index    = order,
                type           = q.get("type", "mcq"),
                question_text  = q["question"],
                options        = q.get("options"),
                correct_answer = q.get("correct_answer") or q.get("expected_answer", ""),
                explanation    = q.get("explanation") or q.get("grading_criteria"),
                points         = q.get("points", 2),
            )
            db.add(question)
            order += 1

    await db.commit()
    await db.refresh(quiz)
    return await _build_quiz_response(quiz, db)


# ── Get Quiz ───────────────────────────────────────────────────────────────────

@router.get("/api/quizzes/{quiz_id}", response_model=QuizResponse)
async def get_quiz(
    quiz_id: str,
    db:      AsyncSession = Depends(get_db),
    user:    User         = Depends(get_current_user),
):
    quiz = await _get_quiz_or_404(quiz_id, user.id, db)
    return await _build_quiz_response(quiz, db)


# ── Start Attempt ──────────────────────────────────────────────────────────────

@router.post("/api/quizzes/{quiz_id}/start", status_code=201)
async def start_attempt(
    quiz_id: str,
    db:      AsyncSession = Depends(get_db),
    user:    User         = Depends(get_current_user),
):
    await _get_quiz_or_404(quiz_id, user.id, db)

    attempt = Attempt(quiz_id=quiz_id, user_id=user.id, status="ongoing")
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)
    return {"attempt_id": attempt.id, "status": attempt.status}


# ── Helpers ────────────────────────────────────────────────────────────────────

async def _get_ready_course(course_id: str, user_id: str, db: AsyncSession) -> Course:
    result = await db.execute(
        select(Course).where(Course.id == course_id, Course.user_id == user_id)
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.status != "ready":
        raise HTTPException(status_code=400, detail="Course is still processing")
    return course


async def _get_quiz_or_404(quiz_id: str, user_id: str, db: AsyncSession) -> Quiz:
    result = await db.execute(
        select(Quiz).join(Course).where(Quiz.id == quiz_id, Course.user_id == user_id)
    )
    quiz = result.scalar_one_or_none()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    return quiz


async def _build_quiz_response(quiz: Quiz, db: AsyncSession) -> QuizResponse:
    result    = await db.execute(
        select(Question).where(Question.quiz_id == quiz.id).order_by(Question.order_index)
    )
    questions = result.scalars().all()

    return QuizResponse(
        id           = quiz.id,
        course_id    = quiz.course_id,
        type         = quiz.type,
        difficulty   = quiz.difficulty,
        total_points = quiz.total_points,
        created_at   = quiz.created_at,
        questions    = [
            QuestionResponse(
                id            = q.id,
                order_index   = q.order_index,
                type          = q.type,
                question_text = q.question_text,
                options       = q.options,
                points        = q.points,
            ) for q in questions
        ],
    )