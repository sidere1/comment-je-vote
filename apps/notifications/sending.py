"""Sending service for publication notifications.

A ``NotificationRequest`` is a one-off email asking to be notified when a
period's results are published. This service:

- only sends for periods whose results are already published (``send on
  publish``),
- deletes the record immediately on a successful send (auto-delete after
  sending),
- retries on failure up to ``NOTIFY_MAX_ATTEMPTS`` and then schedules the
  record for purge after ``NOTIFY_DELETE_AFTER_DAYS``,
- purges any record whose retention deadline has passed.

The notification email is stored encrypted and is decrypted only at send
time; it is never linked to a participant, ballot or session.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .crypto import decrypt
from .models import NotificationRequest


@dataclass
class SendOutcome:
    sent: int = 0
    failed: int = 0
    deferred: int = 0
    purged: int = 0
    error: str | None = None


def enqueue(period, email: str) -> NotificationRequest:
    """Create a pending notification request with the email encrypted."""
    from .crypto import encrypt

    return NotificationRequest.objects.create(
        period=period, email_encrypted=encrypt(email)
    )


def _period_has_published_results(period) -> bool:
    from apps.results.models import CalculationRun

    return CalculationRun.objects.filter(period=period, is_published=True).exists()


def send_pending_notifications() -> SendOutcome:
    """Send every pending/retryable request whose period is published.

    Returns a ``SendOutcome`` tally. Does not raise on a temporary e-mail
    failure; a single unexpected internal error aborts sending and reports it
    via ``outcome.error`` so the command can surface it.
    """
    outcome = SendOutcome()
    outcome.purged += _purge_expired()

    requests = list(
        NotificationRequest.objects.filter(delete_after__isnull=True)
        .select_related("period")
        .order_by("created_at")
    )
    for request in requests:
        if not _period_has_published_results(request.period):
            outcome.deferred += 1
            continue
        try:
            result = _attempt_send(request, outcome)
        except Exception as exc:  # noqa: BLE001 - report and stop cleanly
            outcome.error = str(exc)
            break
        if result == "sent":
            outcome.sent += 1
        elif result == "failed":
            outcome.failed += 1
    return outcome


def _attempt_send(request: NotificationRequest, outcome: SendOutcome) -> str:
    """One attempt to send ``request``; returns 'sent', 'failed' or 'purged'."""
    address = decrypt(request.email_encrypted)
    subject = _subject_for(request.period)
    message = _message_for(request.period)

    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [address],
            fail_silently=False,
        )
    except Exception:  # noqa: BLE001 - transient provider failure, retry below
        request.attempt_count += 1
        request.last_attempt_at = timezone.now()
        if request.attempt_count >= _max_attempts():
            request.status = NotificationRequest.Status.FAILED
            request.delete_after = timezone.now() + timedelta(days=_retention_days())
        else:
            request.status = NotificationRequest.Status.FAILED
        request.save(
            update_fields=[
                "attempt_count",
                "last_attempt_at",
                "status",
                "delete_after",
            ]
        )
        return "failed"

    # Success: delete immediately (auto-delete after sending).
    request.delete()
    return "sent"


def _purge_expired() -> int:
    """Delete records past their retention deadline."""
    now = timezone.now()
    queryset = NotificationRequest.objects.filter(
        delete_after__isnull=False, delete_after__lte=now
    )
    count = queryset.count()
    if count:
        queryset.delete()
    return count


def _max_attempts() -> int:
    return getattr(settings, "NOTIFY_MAX_ATTEMPTS", 5)


def _retention_days() -> int:
    return getattr(settings, "NOTIFY_DELETE_AFTER_DAYS", 7)


def _subject_for(period) -> str:
    from django.utils.translation import gettext as _

    return _("Les résultats de « %(title)s » sont publiés") % {"title": period.title}


def _message_for(period) -> str:
    from django.utils.translation import gettext as _

    return _(
        "Bonjour,\n\nLes résultats du sondage « %(title)s » sont désormais "
        "publiés. Merci d'avoir participé !\n\n— comment-je-vote"
    ) % {"title": period.title}
