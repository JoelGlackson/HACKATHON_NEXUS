"""Email notification helpers for authentication flows."""
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("nexus.auth")


def send_verification_email(*, user, raw_token: str) -> str:
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_token}"
    subject = "Verify your NEXUS account"
    body = (
        f"Hello {user.full_name},\n\n"
        "Welcome to NEXUS — Intelligent Supply Chain Management Platform.\n"
        "Please verify your email address by visiting the link below:\n\n"
        f"{verify_url}\n\n"
        f"Or enter this verification token in the app:\n{raw_token}\n\n"
        f"This link expires in {settings.EMAIL_VERIFICATION_TTL_HOURS} hours.\n"
    )
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
    except Exception as exc:  # pragma: no cover - SMTP outage fallback logging
        logger.warning("Failed to send verification email to %s: %s", user.email, exc)
    return verify_url


def send_password_reset_email(*, user, raw_token: str) -> str:
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
    subject = "Reset your NEXUS password"
    body = (
        f"Hello {user.full_name},\n\n"
        "We received a request to reset your NEXUS account password.\n"
        "Use the link below to set a new password:\n\n"
        f"{reset_url}\n\n"
        f"Or enter this reset token in the app:\n{raw_token}\n\n"
        f"This link expires in {settings.PASSWORD_RESET_TTL_HOURS} hours.\n"
        "If you did not request this, you can safely ignore this message.\n"
    )
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
    except Exception as exc:  # pragma: no cover
        logger.warning("Failed to send password reset email to %s: %s", user.email, exc)
    return reset_url
