"""Celery application configuration for NEXUS background jobs (optional Redis broker)."""
import os

try:
    from celery import Celery
except ImportError:  # pragma: no cover - allows running lightweight dev without celery package
    Celery = None

if Celery is not None:
    env = os.environ.get("DJANGO_ENV", "dev").lower()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod" if env == "prod" else "config.settings.dev")

    app = Celery("nexus")
    app.config_from_object("django.conf:settings", namespace="CELERY")
    app.autodiscover_tasks()
else:
    app = None
