"""Tests for Phase C2 audit logging.

Verifies the audit service produces secret-free summaries with request
correlation, and that the VotingPeriod admin emits create/update/delete and
recount audit events.
"""

import json
import uuid

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.audit.models import AdminAuditEvent
from apps.periods.models import VotingPeriod
from tests.results.conftest import make_candidate, make_participant


@pytest.fixture
def admin_user(db):
    User = get_user_model()
    u = User.objects.create_superuser(
        username=f"au-{uuid.uuid4().hex[:8]}",
        email=f"au-{uuid.uuid4().hex[:8]}@example.com",
        password="supersecret",
    )
    return u


def _make_period():
    return VotingPeriod.objects.create(
        slug=f"audit-{uuid.uuid4().hex[:8]}", title="Audit period"
    )


# --- summarise sanitisation ------------------------------------------------

@pytest.mark.django_db
def test_summarise_drops_sensitive_fields():
    from apps.audit.services import summarise
    from django.contrib.auth.models import User

    user = User.objects.create_user(
        username="u",
        password="hunter2-secret-password!",
        email="someone@example.com",
    )
    summary = summarise(user)
    text = json.dumps(summary)
    assert "hunter2" not in text
    assert "someone@example.com" not in text


@pytest.mark.django_db
def test_record_creates_event_with_correlation():
    from apps.audit.services import record

    period = _make_period()
    req = type("Req", (), {"user": None})()
    event = record(
        "update",
        req,
        object_type="voting_period",
        object_id=period.pk,
        before={"period": {"title": "Old"}},
        after={"period": {"title": "New"}},
    )
    event2 = record("update", req, object_type="voting_period", object_id=period.pk)
    assert event.request_id == event2.request_id  # same request correlates
    assert event.admin_user is None


@pytest.mark.django_db
def test_record_stores_plain_instance_summary():
    from apps.audit.services import record

    period = _make_period()
    event = record(
        "update",
        None,
        object_type="voting_period",
        object_id=period.pk,
        before=period,
    )
    data = json.loads(event.before_summary)
    assert data["slug"] == period.slug


# --- admin wiring ----------------------------------------------------------

def _login(client, admin_user, url):
    assert client.login(username=admin_user.username, password="supersecret")
    response = client.get(url)
    assert response.status_code == 200


@pytest.mark.django_db
def test_admin_update_creates_audit_event_with_before_and_after(client, admin_user):
    period = _make_period()
    url = reverse("admin:periods_votingperiod_change", args=[period.pk])
    _login(client, admin_user, url)

    data = {
        "slug": period.slug,
        "title": "Changed title",
        "status": VotingPeriod.Status.OPEN,
        "first_round_threshold": "2",
        "alternative_publication_threshold": "1",
        "created_at": period.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": period.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "candidates-TOTAL_FORMS": "0",
        "candidates-INITIAL_FORMS": "0",
        "candidates-MIN_NUM_FORMS": "0",
        "candidates-MAX_NUM_FORMS": "1000",
        "method_configurations-TOTAL_FORMS": "0",
        "method_configurations-INITIAL_FORMS": "0",
        "method_configurations-MIN_NUM_FORMS": "0",
        "method_configurations-MAX_NUM_FORMS": "1000",
    }
    response = client.post(url, data)
    assert response.status_code == 302

    event = AdminAuditEvent.objects.get(object_type="voting_period", action="update")
    before = json.loads(event.before_summary)
    after = json.loads(event.after_summary)
    assert before["period"]["title"] == "Audit period"
    assert after["period"]["title"] == "Changed title"
    assert after["period"]["status"] == "open"
    assert event.admin_user_id == admin_user.pk
    assert event.request_id


@pytest.mark.django_db
def test_admin_delete_creates_audit_event(client, admin_user):
    period = _make_period()
    url = reverse("admin:periods_votingperiod_delete", args=[period.pk])
    _login(client, admin_user, url)

    response = client.post(url, {"post": "yes"})
    assert response.status_code == 302
    assert not VotingPeriod.objects.filter(pk=period.pk).exists()

    event = AdminAuditEvent.objects.get(object_type="voting_period", action="delete")
    before = json.loads(event.before_summary)
    assert before["period"]["slug"] == period.slug


@pytest.mark.django_db
def test_admin_recount_action_emits_audit_event(client, admin_user):
    period = VotingPeriod.objects.create(
        slug=f"rec-{uuid.uuid4().hex[:8]}",
        title="Recount",
        status=VotingPeriod.Status.OPEN,
    )
    a = make_candidate(period, "Alpha")
    from apps.ballots.services import submit_ballot

    submit_ballot(period, make_participant(period), "plurality", "single", {"selected": str(a.id)})

    url = reverse("admin:periods_votingperiod_changelist")
    _login(client, admin_user, url)
    response = client.post(
        url,
        {"action": "run_recount_now", "_selected_action": [str(period.pk)]},
    )
    assert response.status_code == 302
    assert AdminAuditEvent.objects.filter(object_type="voting_period", action="recount").exists()
