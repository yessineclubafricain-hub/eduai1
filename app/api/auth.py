"""
app/api/auth.py
POST /api/auth/register            — create account, sends verification email
POST /api/auth/login               — get JWT token (requires verified email)
GET  /api/auth/me                  — current user profile
POST /api/auth/verify-email        — verify email with token
POST /api/auth/resend-verification — resend verification email
POST /api/auth/forgot-password     — request password reset email
POST /api/auth/reset-password      — reset password with token
GET  /api/auth/google              — redirect to Google OAuth consent screen
GET  /api/auth/google/callback     — Google OAuth callback → JWT token
"""

import secrets
import httpx
from datetime import datetime, timedelta
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import User
from app.schemas.schemas import (
    RegisterRequest, LoginRequest, TokenResponse, UserResponse,
    VerifyEmailRequest, ForgotPasswordRequest, ResetPasswordRequest, MessageResponse,
)
from app.core.security import hash_password, verify_password, create_access_token, get_current_user
from app.core.config import settings
from app.core.email import send_verification_email, send_password_reset_email

router = APIRouter(prefix="/api/auth", tags=["Auth"])

GOOGLE_AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USER_URL  = "https://www.googleapis.com/oauth2/v2/userinfo"


def _generate_token() -> str:
    return secrets.token_urlsafe(32)


# ── Register ───────────────────────────────────────────────────────────────────

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    verify_token = _generate_token()
    user = User(
        full_name            = body.full_name,
        email                = body.email,
        password_hash        = hash_password(body.password),
        is_email_verified    = False,
        email_verify_token   = verify_token,
        email_verify_expires = datetime.utcnow() + timedelta(hours=settings.email_verify_expire_hours),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    send_verification_email(user.email, user.full_name, verify_token)
    return user


# ── Login ──────────────────────────────────────────────────────────────────────

@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user   = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.is_email_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in. Check your inbox or request a new link.",
        )
    return {"access_token": create_access_token(user.id)}


# ── Me ─────────────────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


# ── Email Verification ────────────────────────────────────────────────────────

@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(body: VerifyEmailRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email_verify_token == body.token))
    user   = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=400, detail="Invalid or already-used verification link")
    if user.email_verify_expires and user.email_verify_expires < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Verification link has expired. Please request a new one.")

    user.is_email_verified    = True
    user.email_verify_token   = None
    user.email_verify_expires = None
    await db.commit()
    return {"message": "Email verified successfully! You can now log in."}


@router.post("/resend-verification", response_model=MessageResponse)
async def resend_verification(body: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user   = result.scalar_one_or_none()

    if user and not user.is_email_verified:
        verify_token = _generate_token()
        user.email_verify_token   = verify_token
        user.email_verify_expires = datetime.utcnow() + timedelta(hours=settings.email_verify_expire_hours)
        await db.commit()
        send_verification_email(user.email, user.full_name, verify_token)

    return {"message": "If an account exists with that email, a verification link has been sent."}


# ── Password Reset ────────────────────────────────────────────────────────────

@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(body: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user   = result.scalar_one_or_none()

    if user:
        reset_token = _generate_token()
        user.reset_token   = reset_token
        user.reset_expires = datetime.utcnow() + timedelta(minutes=settings.password_reset_expire_minutes)
        await db.commit()
        send_password_reset_email(user.email, user.full_name, reset_token)

    return {"message": "If an account exists with that email, a password reset link has been sent."}


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(body: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.reset_token == body.token))
    user   = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=400, detail="Invalid or already-used reset link")
    if user.reset_expires and user.reset_expires < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Reset link has expired. Please request a new one.")

    user.password_hash = hash_password(body.new_password)
    user.reset_token   = None
    user.reset_expires = None
    await db.commit()
    return {"message": "Password reset successfully! You can now log in with your new password."}


# ── Google OAuth ──────────────────────────────────────────────────────────────

@router.get("/google")
async def google_login():
    """Redirect the user to Google's OAuth consent screen."""
    if not settings.google_client_id:
        raise HTTPException(status_code=501, detail="Google OAuth is not configured.")

    params = {
        "client_id":     settings.google_client_id,
        "redirect_uri":  settings.google_redirect_uri,
        "response_type": "code",
        "scope":         "openid email profile",
        "access_type":   "offline",
        "prompt":        "select_account",
    }
    return RedirectResponse(url=f"{GOOGLE_AUTH_URL}?{urlencode(params)}")


@router.get("/google/callback")
async def google_callback(code: str, db: AsyncSession = Depends(get_db)):
    """
    Google redirects here with a one-time code.
    Exchange it for user info, create or find the user, return a JWT.
    Redirects to frontend with token in URL params.
    """
    if not code:
        return RedirectResponse(f"{settings.frontend_url}/login?error=no_code")

    # 1. Exchange code for access token
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(GOOGLE_TOKEN_URL, data={
            "code":          code,
            "client_id":     settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri":  settings.google_redirect_uri,
            "grant_type":    "authorization_code",
        })

    if token_resp.status_code != 200:
        return RedirectResponse(f"{settings.frontend_url}/login?error=token_exchange_failed")

    access_token = token_resp.json().get("access_token")

    # 2. Fetch user info from Google
    async with httpx.AsyncClient() as client:
        user_resp = await client.get(
            GOOGLE_USER_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )

    if user_resp.status_code != 200:
        return RedirectResponse(f"{settings.frontend_url}/login?error=user_info_failed")

    google_data = user_resp.json()
    google_id   = google_data.get("id")
    email       = google_data.get("email")
    name        = google_data.get("name", email)
    avatar      = google_data.get("picture")

    if not email:
        return RedirectResponse(f"{settings.frontend_url}/login?error=no_email")

    # 3. Find existing user by google_id or email
    result = await db.execute(select(User).where(User.google_id == google_id))
    user   = result.scalar_one_or_none()

    if not user:
        # Try matching by email (user may have registered before with email/pass)
        result = await db.execute(select(User).where(User.email == email))
        user   = result.scalar_one_or_none()

        if user:
            # Link Google account to existing user
            user.google_id         = google_id
            user.avatar_url        = avatar
            user.is_email_verified = True  # Google already verified the email
        else:
            # Create brand new user
            user = User(
                full_name          = name,
                email              = email,
                password_hash      = hash_password(secrets.token_hex(32)),  # random unusable password
                google_id          = google_id,
                avatar_url         = avatar,
                is_email_verified  = True,  # Google accounts are pre-verified
            )
            db.add(user)

    else:
        # Update avatar in case it changed
        user.avatar_url = avatar

    await db.commit()
    await db.refresh(user)

    # 4. Create JWT and redirect to frontend
    jwt_token = create_access_token(user.id)
    return RedirectResponse(f"{settings.frontend_url}/oauth/callback?token={jwt_token}")