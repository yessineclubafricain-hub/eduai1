"""
app/api/courses.py
POST /api/courses/upload       — upload PDF or TXT
GET  /api/courses/             — list my courses
GET  /api/courses/{id}         — course detail
GET  /api/courses/{id}/summary — get AI summary + key points
DELETE /api/courses/{id}       — delete course
"""

import os
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import User, Course, Summary
from app.schemas.schemas import CourseResponse, SummaryResponse
from app.core.security import get_current_user
from app.core.config import settings
from app.services.rag_service import ingest_course, generate_summary
from app.rag.vectorstore import vector_store
from app.core.activity import log_activity

router = APIRouter(prefix="/api/courses", tags=["Courses"])

ALLOWED_TYPES = {"application/pdf", "text/plain"}
ALLOWED_EXTS  = {".pdf", ".txt"}


@router.post("/upload", response_model=CourseResponse, status_code=201)
async def upload_course(
    title: str        = Form(...),
    file:  UploadFile = File(...),
    db:    AsyncSession   = Depends(get_db),
    user:  User           = Depends(get_current_user),
):
    # Validate file type
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported")

    # Check file size
    contents = await file.read()
    size_mb   = len(contents) / (1024 * 1024)
    if size_mb > settings.max_file_size_mb:
        raise HTTPException(status_code=400, detail=f"File too large. Max {settings.max_file_size_mb}MB")

    # Save file to disk
    os.makedirs(settings.upload_dir, exist_ok=True)
    file_path = os.path.join(settings.upload_dir, f"{user.id}_{file.filename}")
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(contents)

    # Create course record
    course = Course(
        user_id   = user.id,
        title     = title,
        file_path = file_path,
        file_type = ext.lstrip("."),
        status    = "processing",
    )
    db.add(course)
    await db.commit()
    await db.refresh(course)

    # Run RAG ingestion pipeline
    try:
        result = await ingest_course(course.id, file_path)
        course.status      = "ready"
        course.chunk_count = result["chunk_count"]
    except Exception as e:
        course.status = "failed"
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

    await db.commit()
    await db.refresh(course)
    await log_activity(db, user.id, 'upload', course.id)
    await db.commit()
    return course


@router.get("/", response_model=list[CourseResponse])
async def list_courses(
    db:   AsyncSession = Depends(get_db),
    user: User         = Depends(get_current_user),
):
    result  = await db.execute(select(Course).where(Course.user_id == user.id).order_by(Course.created_at.desc()))
    courses = result.scalars().all()
    return courses


@router.get("/{course_id}", response_model=CourseResponse)
async def get_course(
    course_id: str,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    course = await _get_course_or_404(course_id, user.id, db)
    return course


@router.get("/{course_id}/summary", response_model=SummaryResponse)
async def get_summary(
    course_id: str,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    course = await _get_course_or_404(course_id, user.id, db)

    if course.status != "ready":
        raise HTTPException(status_code=400, detail="Course is not ready yet")

    # Return cached summary if exists
    result  = await db.execute(select(Summary).where(Summary.course_id == course_id))
    summary = result.scalar_one_or_none()

    if not summary:
        # Generate and cache it
        data    = await generate_summary(course_id)
        summary = Summary(
            course_id    = course_id,
            summary_text = data["summary"],
            key_points   = data["key_points"],
        )
        db.add(summary)
        await db.commit()
        await db.refresh(summary)
        await log_activity(db, user.id, 'summary', course_id)
        await db.commit()

    return SummaryResponse(
        course_id  = summary.course_id,
        summary    = summary.summary_text,
        key_points = summary.key_points,
        created_at = summary.created_at,
    )


@router.delete("/{course_id}", status_code=204)
async def delete_course(
    course_id: str,
    db:        AsyncSession = Depends(get_db),
    user:      User         = Depends(get_current_user),
):
    course = await _get_course_or_404(course_id, user.id, db)

    # Remove vectors from ChromaDB
    vector_store.delete_course(course_id)

    # Remove file from disk
    if os.path.exists(course.file_path):
        os.remove(course.file_path)

    await db.delete(course)
    await db.commit()


# ── Helper ─────────────────────────────────────────────────────────────────────

async def _get_course_or_404(course_id: str, user_id: str, db: AsyncSession) -> Course:
    result = await db.execute(
        select(Course).where(Course.id == course_id, Course.user_id == user_id)
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course