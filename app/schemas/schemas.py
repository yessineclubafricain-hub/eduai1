"""
app/schemas/schemas.py
Pydantic v2 schemas — request bodies and response shapes for every endpoint.
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal
from datetime import datetime


# ══════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════

class RegisterRequest(BaseModel):
    full_name: str  = Field(..., min_length=2, max_length=100)
    email:     EmailStr
    password:  str  = Field(..., min_length=6)

class LoginRequest(BaseModel):
    email:    EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"

class UserResponse(BaseModel):
    id:                str
    full_name:         str
    email:             str
    is_email_verified: bool
    avatar_url:        Optional[str] = None
    created_at:        datetime

    class Config:
        from_attributes = True

class VerifyEmailRequest(BaseModel):
    token: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token:        str
    new_password: str = Field(..., min_length=6)

class MessageResponse(BaseModel):
    message: str


# ══════════════════════════════════════════════════════
# COURSES
# ══════════════════════════════════════════════════════

class CourseResponse(BaseModel):
    id:          str
    title:       str
    file_type:   str
    status:      str
    chunk_count: int
    created_at:  datetime

    class Config:
        from_attributes = True

class SummaryResponse(BaseModel):
    course_id:  str
    summary:    str
    key_points: list[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════════════
# QUIZ
# ══════════════════════════════════════════════════════

class GenerateQCMRequest(BaseModel):
    n_questions: int                          = Field(10, ge=3, le=30)
    difficulty:  Literal["easy","medium","hard"] = "medium"

class GenerateExamRequest(BaseModel):
    n_mcq:      int                           = Field(10, ge=3, le=20)
    n_open:     int                           = Field(3,  ge=1, le=10)
    difficulty: Literal["easy","medium","hard"] = "medium"
    duration:   int                           = Field(90, ge=30, le=180)

class QuestionResponse(BaseModel):
    id:             str
    order_index:    int
    type:           str
    question_text:  str
    options:        Optional[dict]
    points:         int

    class Config:
        from_attributes = True

class QuizResponse(BaseModel):
    id:           str
    course_id:    str
    type:         str
    difficulty:   str
    total_points: int
    questions:    list[QuestionResponse]
    created_at:   datetime

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════════════
# ATTEMPTS & ANSWERS
# ══════════════════════════════════════════════════════

class AnswerInput(BaseModel):
    question_id: str
    answer:      str

class SubmitAnswersRequest(BaseModel):
    answers: list[AnswerInput]

class AnswerResult(BaseModel):
    question_id:     str
    type:            str
    correct:         bool
    score_given:     float
    max_score:       float
    explanation:     Optional[str]
    topic_to_review: Optional[str] = None

class WeakPoint(BaseModel):
    topic:        str
    description:  str
    priority:     str
    study_advice: str

class CorrectionResponse(BaseModel):
    attempt_id:       str
    score:            float
    raw_score:        float
    total_points:     int
    per_question:     list[AnswerResult]
    weak_points:      list[WeakPoint]
    overall_feedback: str
    encouragement:    str


# ══════════════════════════════════════════════════════
# RESULTS HISTORY
# ══════════════════════════════════════════════════════

class ResultSummary(BaseModel):
    id:              str
    attempt_id:      str
    score_out_of_20: float
    weak_points:     list
    created_at:      datetime

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════════════
# PROFILE / STATS
# ══════════════════════════════════════════════════════

class ScorePoint(BaseModel):
    date:  datetime
    score: float

class ProfileStats(BaseModel):
    total_courses:    int
    total_attempts:   int
    average_score:    float
    best_score:       float
    total_quizzes:    int
    total_exams:      int
    recent_scores:    list[ScorePoint]
    top_weak_topics:  list[str]
    current_streak:   int = 0
    longest_streak:   int = 0