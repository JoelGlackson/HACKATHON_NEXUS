from .models import Notification


def create_notification(
    *,
    recipient,
    title: str,
    message: str,
    category: str = Notification.Category.SYSTEM,
    severity: str = Notification.Severity.INFO,
    related_object_type: str = "",
    related_object_id="",
) -> Notification:
    return Notification.objects.create(
        recipient=recipient,
        title=title[:160],
        message=message,
        category=category,
        severity=severity,
        related_object_type=related_object_type,
        related_object_id=str(related_object_id) if related_object_id else "",
    )
