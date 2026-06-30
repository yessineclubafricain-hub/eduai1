"""
app/api/ai.py
POST /api/courses/{id}/chat           — chat with course (RAG Q&A)
GET  /api/courses/{id}/flashcards     — generate flashcards
GET  /api/courses/{id}/difficulty     — suggest difficulty based on past scores
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import User, Course, Quiz, Attempt, Result
from app.core.security import get_current_user
from app.services.rag_service import chat_with_course, generate_flashcards, suggest_difficulty

router = APIRouter(tags=["AI Features"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role:    str   # "user" | "assistant"
    content: str

class ChatRequest(BaseModel):
    question: str
    history:  list[ChatMessage] = []

class FlashcardsRequest(BaseModel):
    n_cards: int = 15

class ChatResponse(BaseModel):
    answer: str


# ── Chat ───────────────────────────────────────────────────────────────────────

@router.post("/api/courses/{course_id}/chat", response_model=ChatResponse)
async def chat(
    course_id: str,
    body:      ChatRequest,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    course = await _get_ready_course(course_id, user.id, db)

    history = [{"role": m.role, "content": m.content} for m in body.history]

    answer = await chat_with_course(
        course_id = course_id,
        question  = body.question,
        history   = history,
    )
    return {"answer": answer}


# ── Flashcards ─────────────────────────────────────────────────────────────────

@router.post("/api/courses/{course_id}/flashcards")
async def flashcards(
    course_id: str,
    body:      FlashcardsRequest,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    await _get_ready_course(course_id, user.id, db)

    cards = await generate_flashcards(
        course_id = course_id,
        n_cards   = body.n_cards,
    )
    return {"cards": cards, "total": len(cards)}


# ── Difficulty Suggestion ─────────────────────────────────────────────────────

@router.get("/api/courses/{course_id}/difficulty")
async def difficulty_suggestion(
    course_id: str,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    await _get_ready_course(course_id, user.id, db)

    # Get past scores for this course
    results = await db.execute(
        select(Result.score_out_of_20)
        .join(Attempt, Result.attempt_id == Attempt.id)
        .join(Quiz,    Attempt.quiz_id   == Quiz.id)
        .where(Quiz.course_id == course_id, Attempt.user_id == user.id)
        .order_by(Attempt.submitted_at.desc())
        .limit(10)
    )
    scores = [r[0] for r in results.all()]

    suggestion = await suggest_difficulty(course_id, scores)
    return {**suggestion, "past_scores": scores}


# ── Helper ─────────────────────────────────────────────────────────────────────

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