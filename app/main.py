"""
app/main.py
FastAPI application entry point.
Run with: uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database import init_db
from app.api import auth, courses, quiz, results, users, ai

app = FastAPI(
    title       = settings.app_name,
    description = "AI-powered learning assistant for Tunisian students",
    version     = "1.0.0",
    docs_url    = "/docs",
    redoc_url   = "/redoc",
)

# ── CORS (allow React frontend) ────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["http://localhost:5173", "http://localhost:3000"],
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(courses.router)
app.include_router(quiz.router)
app.include_router(results.router)
app.include_router(users.router)
app.include_router(ai.router)

# ── Startup ────────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    await init_db()  # creates all tables automatically
    print(f"✅ {settings.app_name} started — docs at http://localhost:8000/docs")

@app.get("/")
async def root():
    return {"app": settings.app_name, "status": "running", "docs": "/docs"}