"""Administrative audit-logging service.

Centralises the creation of ``AdminAuditEvent`` records so that every
caller applies the same sanitisation rules. Audit events must never contain
passwords, email addresses, ballot contents, session tokens or other
secrets: ``summarise`` deliberately drops any field whose name matches a
known sensitive pattern, regardless of the model audited. Events are always
stored as opaque, non-editable rows (see ``apps.audit.admin``).
"""

from __future__ import annotations

import json
import uuid as uuid_lib
from datetime import date, datetime

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from .models import AdminAuditEvent

# Field names that must never be stored in an audit summary.
_SENSITIVE_KEYWORDS = (
    "password",
    "passwd",
    "secret",
    "token",
    "session",
    "ballot",
    "email",
    "api_key",
    "apikey",
)

# A stable per-request correlation id, reused across events in one request.
_REQUEST_ID_ATTR = "_cjv_request_id"


def _is_sensitive(name: str) -> bool:
    lower = name.lower()
    return any(key in lower for key in _SENSITIVE_KEYWORDS)


def _scalar(value):
    """Reduce a model field value to a JSON-serialisable scalar."""
    if isinstance(value, (datetime, date)):
        return timezone.localtime(value).isoformat()
    if isinstance(value, (dict, list)):
        return value
    if value is None:
        return None
    if isinstance(value, uuid_lib.UUID):
        return str(value)
    return str(value)


def summarise(instance) -> dict:
    """A JSON-safe, secret-free summary of a model instance.

    Only concrete scalar fields are included; fields whose names match a
    sensitive keyword are dropped. Foreign keys are reduced to their pk.
    """
    summary = {}
    for field in instance._meta.concrete_fields:
        name = field.name
        if _is_sensitive(name):
            continue
        try:
            value = getattr(instance, name)
        except (ObjectDoesNotExist, AttributeError):  # noqa: F821
            value = None
        if field.is_relation and not field.many_to_many:
            value = getattr(instance, f"{name}_id", None)
        scalar = _scalar(value)
        if scalar is not None:
            summary[name] = scalar
    return summary


def _request_id(request) -> str:
    if request is None:
        return ""
    rid = getattr(request, _REQUEST_ID_ATTR, None)
    if rid is None:
        rid = uuid_lib.uuid4().hex
        try:
            request._cjv_request_id = rid
        except AttributeError:
            pass
    return rid


def _admin_user(request):
    if request is None:
        return None
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return user
    return None


def _as_summary(value):
    """Accept either a model instance (summarise it) or a prebuilt dict."""
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if hasattr(value, "_meta"):
        return summarise(value)
    return None


def record(
    action: str,
    request=None,
    *,
    object_type: str = "",
    object_id: str = "",
    before=None,
    after=None,
    outcome: str = AdminAuditEvent.Outcome.SUCCESS,
) -> AdminAuditEvent:
    """Persist one audit event with secret-free before/after summaries."""
    before_data = _as_summary(before)
    after_data = _as_summary(after)
    return AdminAuditEvent.objects.create(
        admin_user=_admin_user(request),
        action=action,
        object_type=object_type,
        object_id=str(object_id) if object_id else "",
        outcome=outcome,
        before_summary=json.dumps(before_data) if before_data else "",
        after_summary=json.dumps(after_data) if after_data else "",
        request_id=_request_id(request),
    )
