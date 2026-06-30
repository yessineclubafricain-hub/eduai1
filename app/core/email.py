"""
app/core/email.py
Sends transactional emails (verification, password reset) via Gmail SMTP.

Setup required:
  1. Go to myaccount.google.com/apppasswords
  2. Create an App Password for "Mail"
  3. Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env
"""

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.core.config import settings

logger = logging.getLogger(__name__)

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def _send_email(to_email: str, subject: str, html_body: str) -> bool:
    """
    Low-level email sender using Gmail SMTP.
    Returns True on success, False on failure (never raises — auth shouldn't break if email fails).
    """
    if not settings.gmail_address or not settings.gmail_app_password:
        logger.warning(f"Email not configured. Would have sent '{subject}' to {to_email}")
        logger.warning(f"HTML body preview: {html_body[:200]}...")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"EduAI <{settings.gmail_address}>"
    msg["To"]      = to_email
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(settings.gmail_address, settings.gmail_app_password)
            server.sendmail(settings.gmail_address, to_email, msg.as_string())
        logger.info(f"Email sent: '{subject}' → {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


def _email_wrapper(title: str, body_html: str, button_text: str, button_url: str) -> str:
    """Shared HTML template for all transactional emails."""
    return f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 480px; margin: 0 auto; padding: 32px 24px; background: #0B0D13; color: #E8ECF4;">
        <div style="text-align: center; margin-bottom: 24px;">
            <span style="font-size: 20px; font-weight: 700; color: #ffffff;">📚 EduAI</span>
        </div>
        <div style="background: #181C28; border: 1px solid #232840; border-radius: 12px; padding: 28px;">
            <h2 style="color: #ffffff; font-size: 18px; margin: 0 0 12px;">{title}</h2>
            <p style="color: #9CA3AF; font-size: 14px; line-height: 1.6; margin: 0 0 20px;">{body_html}</p>
            <a href="{button_url}" style="display: inline-block; background: #2452eb; color: white; text-decoration: none; padding: 12px 24px; border-radius: 10px; font-weight: 600; font-size: 14px;">{button_text}</a>
            <p style="color: #5B6280; font-size: 12px; margin-top: 20px;">If the button doesn't work, copy this link:<br/>{button_url}</p>
        </div>
        <p style="text-align: center; color: #5B6280; font-size: 11px; margin-top: 20px;">EduAI — AI-powered learning for Tunisian students</p>
    </div>
    """


def send_verification_email(to_email: str, full_name: str, token: str) -> bool:
    """Send the 'verify your email' link after registration."""
    url = f"{settings.frontend_url}/verify-email?token={token}"
    html = _email_wrapper(
        title=f"Welcome, {full_name}! 👋",
        body_html="Please verify your email address to activate your EduAI account and start uploading courses.",
        button_text="Verify my email",
        button_url=url,
    )
    return _send_email(to_email, "Verify your EduAI account", html)


def send_password_reset_email(to_email: str, full_name: str, token: str) -> bool:
    """Send the password reset link."""
    url = f"{settings.frontend_url}/reset-password?token={token}"
    html = _email_wrapper(
        title="Reset your password",
        body_html=f"Hi {full_name}, we received a request to reset your password. This link expires in 30 minutes. If you didn't request this, you can safely ignore this email.",
        button_text="Reset my password",
        button_url=url,
    )
    return _send_email(to_email, "Reset your EduAI password", html)