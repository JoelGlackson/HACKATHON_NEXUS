"""Optional Celery background tasks for non-critical email delivery."""
from .email_service import send_operational_email

try:
    from celery import shared_task
except ImportError:  # pragma: no cover
    def shared_task(fn):
        fn.delay = fn
        return fn


@shared_task
def send_operational_email_task(**kwargs) -> bool:
    return send_operational_email(**kwargs)


def dispatch_operational_email(**kwargs) -> None:
    """Queue via Celery when broker is configured, otherwise execute synchronously."""
    from django.conf import settings

    if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", True):
        send_operational_email(**kwargs)
    else:
        try:
            send_operational_email_task.delay(**kwargs)
        except Exception:
            send_operational_email(**kwargs)
