"""Helper service for writing immutable audit log entries."""
import logging
from typing import Any

from .models import AuditLog

logger = logging.getLogger("nexus.audit")


def get_client_ip(request) -> str | None:
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def get_user_agent(request) -> str:
    if request is None:
        return ""
    return str(request.META.get("HTTP_USER_AGENT", ""))[:255]


def log_audit_event(
    *,
    action: str,
    category: str = AuditLog.Category.SYSTEM,
    actor=None,
    actor_email: str = "",
    resource_type: str = "",
    resource_id: Any = "",
    summary: str = "",
    metadata: dict[str, Any] | None = None,
    request=None,
) -> AuditLog:
    resolved_email = actor_email or (getattr(actor, "email", "") if actor is not None else "")
    entry = AuditLog.objects.create(
        actor=actor if (actor is not None and getattr(actor, "is_authenticated", False)) else None,
        actor_email=resolved_email,
        action=action,
        category=category,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id not in (None, "") else "",
        summary=summary[:255],
        metadata=metadata or {},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )
    logger.info("AUDIT %s | actor=%s | resource=%s:%s", action, resolved_email or "anon", resource_type, resource_id)
    return entry
