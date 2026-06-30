"""
app/models/models.py
SQLAlchemy ORM models — maps Python classes to PostgreSQL tables.
"""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Boolean, Integer, Float,
    DateTime, Text, ForeignKey, Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    pass


def gen_uuid():
    return str(uuid.uuid4())


# ── Users ──────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    full_name       = Column(String(100), nullable=False)
    email           = Column(String(150), unique=True, nullable=False, index=True)
    password_hash   = Column(String(255), nullable=False)
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime, default=datetime.utcnow)

    # Google OAuth
    google_id            = Column(String(255), nullable=True, unique=True)
    avatar_url           = Column(String(500), nullable=True)

    # Email verification
    is_email_verified    = Column(Boolean, default=False)
    email_verify_token   = Column(String(255), nullable=True, unique=True)
    email_verify_expires = Column(DateTime, nullable=True)

    # Password reset
    reset_token   = Column(String(255), nullable=True, unique=True)
    reset_expires = Column(DateTime, nullable=True)

    courses  = relationship("Course",  back_populates="user",  cascade="all, delete")
    attempts = relationship("Attempt", back_populates="user",  cascade="all, delete")


# ── Courses ────────────────────────────────────────────────────────────────────
class Course(Base):
    __tablename__ = "courses"

    id         = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id    = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    title      = Column(String(200), nullable=False)
    file_path  = Column(Text, nullable=False)
    file_type  = Column(SAEnum("pdf", "txt", name="file_type_enum"), nullable=False)
    status     = Column(SAEnum("processing", "ready", "failed", name="course_status_enum"), default="processing")
    chunk_count= Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user    = relationship("User",    back_populates="courses")
    summary = relationship("Summary", back_populates="course", uselist=False, cascade="all, delete")
    quizzes = relationship("Quiz",    back_populates="course", cascade="all, delete")


# ── Summaries ──────────────────────────────────────────────────────────────────
class Summary(Base):
    __tablename__ = "summaries"

    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    course_id    = Column(UUID(as_uuid=False), ForeignKey("courses.id"), nullable=False, unique=True)
    summary_text = Column(Text, nullable=False)
    key_points   = Column(JSONB, default=list)
    created_at   = Column(DateTime, default=datetime.utcnow)

    course = relationship("Course", back_populates="summary")


# ── Quizzes ────────────────────────────────────────────────────────────────────
class Quiz(Base):
    __tablename__ = "quizzes"

    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    course_id    = Column(UUID(as_uuid=False), ForeignKey("courses.id"), nullable=False)
    type         = Column(SAEnum("qcm", "exam", name="quiz_type_enum"), nullable=False)
    difficulty   = Column(SAEnum("easy", "medium", "hard", name="difficulty_enum"), default="medium")
    total_points = Column(Integer, default=20)
    created_at   = Column(DateTime, default=datetime.utcnow)

    course    = relationship("Course",   back_populates="quizzes")
    questions = relationship("Question", back_populates="quiz", cascade="all, delete")
    attempts  = relationship("Attempt",  back_populates="quiz", cascade="all, delete")


# ── Questions ──────────────────────────────────────────────────────────────────
class Question(Base):
    __tablename__ = "questions"

    id             = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    quiz_id        = Column(UUID(as_uuid=False), ForeignKey("quizzes.id"), nullable=False)
    order_index    = Column(Integer, nullable=False)
    type           = Column(SAEnum("mcq", "open", name="question_type_enum"), nullable=False)
    question_text  = Column(Text, nullable=False)
    options        = Column(JSONB, nullable=True)   # { A, B, C, D } for MCQ
    correct_answer = Column(Text, nullable=False)
    explanation    = Column(Text, nullable=True)
    points         = Column(Integer, default=2)

    quiz    = relationship("Quiz",   back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete")


# ── Attempts ───────────────────────────────────────────────────────────────────
class Attempt(Base):
    __tablename__ = "attempts"

    id           = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    quiz_id      = Column(UUID(as_uuid=False), ForeignKey("quizzes.id"), nullable=False)
    user_id      = Column(UUID(as_uuid=False), ForeignKey("users.id"),  nullable=False)
    started_at   = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime, nullable=True)
    status       = Column(SAEnum("ongoing", "submitted", name="attempt_status_enum"), default="ongoing")

    quiz    = relationship("Quiz",   back_populates="attempts")
    user    = relationship("User",   back_populates="attempts")
    answers = relationship("Answer", back_populates="attempt", cascade="all, delete")
    result  = relationship("Result", back_populates="attempt", uselist=False, cascade="all, delete")


# ── Answers ────────────────────────────────────────────────────────────────────
class Answer(Base):
    __tablename__ = "answers"

    id             = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    attempt_id     = Column(UUID(as_uuid=False), ForeignKey("attempts.id"), nullable=False)
    question_id    = Column(UUID(as_uuid=False), ForeignKey("questions.id"), nullable=False)
    student_answer = Column(Text, nullable=False)
    is_correct     = Column(Boolean, nullable=True)
    score_given    = Column(Float,   nullable=True)
    explanation    = Column(Text,    nullable=True)

    attempt  = relationship("Attempt",  back_populates="answers")
    question = relationship("Question", back_populates="answers")


# ── Results ────────────────────────────────────────────────────────────────────
class Result(Base):
    __tablename__ = "results"

    id              = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    attempt_id      = Column(UUID(as_uuid=False), ForeignKey("attempts.id"), nullable=False, unique=True)
    total_score     = Column(Float, nullable=False)
    score_out_of_20 = Column(Float, nullable=False)
    weak_points     = Column(JSONB, default=list)
    overall_feedback= Column(Text,  nullable=True)
    encouragement   = Column(Text,  nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)

    attempt = relationship("Attempt", back_populates="result")


# ── Activity Log (for streak tracking) ────────────────────────────────────────
class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id         = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id    = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    activity   = Column(String(50), nullable=False)  # upload, summary, qcm, exam, attempt
    course_id  = Column(UUID(as_uuid=False), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", backref="activities")