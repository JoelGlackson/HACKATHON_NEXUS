"""Email notification helpers for authentication flows using responsive HTML + text templates."""
from django.conf import settings

from notifications.email_service import send_templated_email


def send_verification_email(*, user, raw_token: str) -> str:
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_token}"
    send_templated_email(
        to_email=user.email,
        subject="Verify your NEXUS account",
        html_template="emails/auth_action.html",
        text_template="emails/auth_action.txt",
        context={
            "recipient_name": user.full_name,
            "heading": "Confirm your email address",
            "message": (
                "Welcome to NEXUS — Intelligent Supply Chain Management Platform. "
                "Please verify your email address to secure your account."
            ),
            "action_url": verify_url,
            "action_label": "Verify Email Address",
            "token_hint": raw_token,
            "footer_note": f"This verification token expires in {settings.EMAIL_VERIFICATION_TTL_HOURS} hours.",
        },
    )
    return verify_url


def send_password_reset_email(*, user, raw_token: str) -> str:
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
    send_templated_email(
        to_email=user.email,
        subject="Reset your NEXUS password",
        html_template="emails/auth_action.html",
        text_template="emails/auth_action.txt",
        context={
            "recipient_name": user.full_name,
            "heading": "Password reset request",
            "message": "We received a request to reset your NEXUS account password. Use the button or token below.",
            "action_url": reset_url,
            "action_label": "Reset Password",
            "token_hint": raw_token,
            "footer_note": (
                f"This token expires in {settings.PASSWORD_RESET_TTL_HOURS} hours. "
                "If you did not request this, you can safely ignore this email."
            ),
        },
    )
    return reset_url


def send_password_changed_email(*, user) -> None:
    send_templated_email(
        to_email=user.email,
        subject="Your NEXUS password was changed",
        html_template="emails/auth_action.html",
        text_template="emails/auth_action.txt",
        context={
            "recipient_name": user.full_name,
            "heading": "Password updated",
            "message": "Your NEXUS account password was recently changed. If this was not you, contact an administrator immediately.",
            "action_url": f"{settings.FRONTEND_URL}/login",
            "action_label": "Sign In to NEXUS",
        },
        dedupe_key=f"pwd-changed:{user.id}",
        dedupe_ttl_seconds=60,
    )
