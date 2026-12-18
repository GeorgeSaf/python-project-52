"""
WSGI config for task_manager project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import os

import sentry_sdk
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'task_manager.settings')

application = get_wsgi_application()

# Temporary test, enabled only by a Render environment variable.
if (
    os.getenv("RENDER") == "true"
    and os.getenv("SENTRY_DSN")
    and os.getenv("SENTRY_SMOKE_TEST") == "1"
):
    try:
        raise RuntimeError("Hexlet Sentry smoke test from Render")
    except RuntimeError as error:
        sentry_sdk.capture_exception(error)
        sentry_sdk.flush(timeout=5)
