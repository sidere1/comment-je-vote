"""Structured logging config (Phase E2)."""

import importlib
import logging
import io

from django.conf import settings


def _fresh_logger():
    """Return a logger writing into a string buffer."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)

    logger = logging.getLogger("comment_je_vote")
    logger.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter(settings.LOGGING["formatters"]["epoch"]["format"]))
    logger.handlers[:] = [handler]
    logger.propagate = False

    return stream, logger


def test_logging_config_is_configured():
    """base.py must expose a usable LOGGING dict with our named loggers."""
    cfg = settings.LOGGING
    assert cfg["formatters"]["epoch"]["format"].count("%(") >= 5
    # gunicorn access/error loggers exist so operators can target them.
    for name in ("gunicorn.access", "gunicorn.error", "comment_je_vote"):
        assert name in cfg["loggers"]
    # root uses the env-controlled level (INFO unless overridden).
    assert cfg["root"]["level"].isupper()


def test_logger_emits_structured_line():
    """Domain loggers propagate name/level/message/func context."""
    stream, logger = _fresh_logger()
    logger.warning("boom %s", "details")
    line = stream.getvalue()
    assert "WARNING" in line
    assert "comment_je_vote" in line
    assert "boom details" in line


def test_django_request_logger_is_quiet_at_info():
    """django.request should not warn at INFO level (per-request noise)."""
    cfg = settings.LOGGING
    assert cfg["loggers"]["django.request"]["level"] == "WARNING"


def test_audit_logging_unaffected_by_disable_existing_loggers():
    """Our config keeps existing loggers enabled (audit service relies on it)."""
    assert settings.LOGGING["disable_existing_loggers"] is False
    # The audit logger name space should still be importable as a module logger.
    from apps.audit.services import record  # noqa: F401
    assert record is not None


def test_settings_module_imports_without_sentry_dsn():
    """Settings import cleanly with no SENTRY_DSN set (default, no dependency)."""
    import config.settings.base as base_module
    importlib.reload(base_module)
    assert base_module.env("SENTRY_DSN") == ""

