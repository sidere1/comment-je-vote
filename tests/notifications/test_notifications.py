"""Tests for Phase C3a publication e-mail notifications.

Verifies that submission stores an encrypted (never plaintext) email, that
successful sending deletes the request immediately, that failures retry and
are then purged, and that only periods with published results are sent.
"""

from unittest import mock

import pytest
from django.utils import timezone

from apps.notifications.models import NotificationRequest
from apps.notifications.sending import enqueue, send_pending_notifications
from apps.results.services import refresh_run
from tests.results.conftest import (
    make_candidate,
    make_participant,
    make_period,
    submit,
)

pytestmark = pytest.mark.django_db


def _publish(period, method="approval"):
    """Create a published CalculationRun for ``period``."""
    a = make_candidate(period, "Alpha")
    submit(period, make_participant(period), method, entries=[{"pc": a, "approved": True}])
    return refresh_run(period, method, publish=True)


def _notify_url(period):
    return f"/fr/{period.slug}/notify/"


# --- submission (encrypted at rest) ----------------------------------------

def test_submit_store_is_encrypted_not_plaintext(client):
    period = make_period()
    response = client.post(_notify_url(period), {"email": "alice@example.com"})
    assert response.status_code == 302

    req = NotificationRequest.objects.get(period=period)
    blob = bytes(req.email_encrypted)
    assert b"alice@example.com" not in blob
    assert b"example.com" not in blob

    from apps.notifications.crypto import decrypt

    assert decrypt(blob) == "alice@example.com"
    assert req.status == NotificationRequest.Status.PENDING
    assert req.attempt_count == 0


def test_submit_invalid_email_rejected(client):
    period = make_period()
    response = client.post(_notify_url(period), {"email": "not-an-email"})
    assert response.status_code == 302
    assert not NotificationRequest.objects.filter(period=period).exists()


def test_period_page_renders_notify_form(client):
    period = make_period()
    response = client.get(f"/fr/{period.slug}/")
    assert response.status_code == 200
    body = response.content.decode()
    assert "notify/" in body
    assert "email" in body


# --- sending ---------------------------------------------------------------

def test_send_deletes_on_success(client):
    period = make_period()
    _publish(period)
    req = enqueue(period, "bob@example.com")

    with mock.patch("apps.notifications.sending.send_mail") as send:
        outcome = send_pending_notifications()

    assert send.call_count == 1
    assert outcome.sent == 1
    assert outcome.failed == 0
    assert not NotificationRequest.objects.filter(pk=req.pk).exists()


def test_send_defers_unpublished_periods(client):
    period = make_period()
    req = enqueue(period, "carol@example.com")

    with mock.patch("apps.notifications.sending.send_mail") as send:
        outcome = send_pending_notifications()

    assert send.call_count == 0
    assert outcome.deferred == 1
    assert outcome.sent == 0
    assert NotificationRequest.objects.filter(pk=req.pk, status="pending").exists()


def test_failures_retry_then_schedule_purge(client, settings):
    period = make_period()
    _publish(period)
    req = enqueue(period, "dave@example.com")
    settings.NOTIFY_MAX_ATTEMPTS = 2

    with mock.patch(
        "apps.notifications.sending.send_mail", side_effect=RuntimeError("smtp down")
    ):
        outcome = send_pending_notifications()
        assert outcome.failed == 1
    req.refresh_from_db()
    assert req.attempt_count == 1
    assert req.status == NotificationRequest.Status.FAILED
    assert req.delete_after is None  # still within retry budget

    with mock.patch(
        "apps.notifications.sending.send_mail", side_effect=RuntimeError("smtp down")
    ):
        outcome = send_pending_notifications()
        assert outcome.failed == 1
    req.refresh_from_db()
    assert req.attempt_count == 2
    assert req.delete_after is not None  # scheduled for purge
    assert req.status == NotificationRequest.Status.FAILED


def test_expired_requests_are_purged(client, settings):
    period = make_period()
    _publish(period)
    req = enqueue(period, "erin@example.com")
    # Leave the record un-sent but force a past retention deadline; it must be
    # removed on the next send pass even though the period is publishable.
    req.delete_after = timezone.now() - timezone.timedelta(days=1)
    req.status = NotificationRequest.Status.FAILED
    req.save()

    with mock.patch("apps.notifications.sending.send_mail") as send:
        outcome = send_pending_notifications()

    assert send.call_count == 0
    assert outcome.purged == 1
    assert not NotificationRequest.objects.filter(pk=req.pk).exists()


# --- management command ----------------------------------------------------

def test_send_notifications_command_runs(client):
    period = make_period()
    _publish(period)
    enqueue(period, "frank@example.com")

    from io import StringIO

    from django.core.management import call_command

    out = StringIO()
    with mock.patch("apps.notifications.sending.send_mail") as send:
        call_command("send_notifications", stdout=out)

    assert send.call_count == 1
    assert "sent=1" in out.getvalue()


def test_send_notifications_dry_run_writes_nothing(client):
    period = make_period()
    enqueue(period, "grace@example.com")

    from io import StringIO

    from django.core.management import call_command

    out = StringIO()
    with mock.patch("apps.notifications.sending.send_mail") as send:
        call_command("send_notifications", "--dry-run", stdout=out)

    assert send.call_count == 0
    assert "1 notification request" in out.getvalue()
    assert NotificationRequest.objects.filter(period=period).exists()
