"""Production-ready SMTP email delivery service with HTML/text templates, deduplication, and safe logging."""
from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger("nexus.email")


def send_templated_email(
    *,
    to_email: str,
    subject: str,
    html_template: str,
    text_template: str,
    context: dict[str, Any],
    dedupe_key: str | None = None,
    dedupe_ttl_seconds: int = 300,
) -> bool:
    """Send a responsive HTML + plain-text email safely. Never logs passwords, tokens, or secrets."""
    if not to_email:
        return False

    if dedupe_key:
        cache_key = f"nexus_email_sent:{dedupe_key}"
        if cache.get(cache_key):
            logger.info("Skipped duplicate email for key=%s", dedupe_key)
            return False

    merged_ctx = {"subject": subject, **context}
    try:
        text_body = render_to_string(text_template, merged_ctx)
        html_body = render_to_string(html_template, merged_ctx)
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=False)
        if dedupe_key:
            cache.set(f"nexus_email_sent:{dedupe_key}", True, timeout=dedupe_ttl_seconds)
        logger.info("Email delivered | template=%s | recipient=%s", text_template, to_email)
        return True
    except Exception as exc:
        logger.error(
            "Email delivery failed | template=%s | recipient=%s | error=%s",
            text_template,
            to_email,
            type(exc).__name__,
        )
        return False


def send_operational_email(
    *,
    to_email: str,
    recipient_name: str,
    subject: str,
    badge: str,
    heading: str,
    message: str,
    details: list[tuple[str, str]] | None = None,
    action_url: str = "",
    action_label: str = "Open NEXUS",
    dedupe_key: str | None = None,
) -> bool:
    return send_templated_email(
        to_email=to_email,
        subject=subject,
        html_template="emails/operational_alert.html",
        text_template="emails/operational_alert.txt",
        context={
            "recipient_name": recipient_name or "Valued Partner",
            "badge": badge,
            "heading": heading,
            "message": message,
            "details": details or [],
            "action_url": action_url,
            "action_label": action_label,
        },
        dedupe_key=dedupe_key,
    )
