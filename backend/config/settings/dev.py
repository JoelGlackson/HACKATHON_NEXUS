"""Development settings for NEXUS."""
from .base import *  # noqa: F401,F403

DEBUG = env_bool("DJANGO_DEBUG", True)  # noqa: F405
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1", "testserver"])  # noqa: F405

# Allow exposing dev verification/reset tokens in API responses ONLY in dev when opted in
EXPOSE_DEV_AUTH_TOKENS = env_bool("EXPOSE_DEV_AUTH_TOKENS", True)  # noqa: F405
