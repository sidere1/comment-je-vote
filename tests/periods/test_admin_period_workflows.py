"""Tests for the Phase C1 voting-period admin workflows.

Covers the period-scoped candidate snapshot and method configuration
inlines, the lifecycle status actions, and the "run recount now" action
that reuses the results refresh service.
"""

import uuid

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.ballots.services import submit_ballot
from apps.candidates.models import Candidate, PeriodCandidate
from apps.counting.models import MethodConfiguration
from apps.periods.models import VotingPeriod
from apps.results.models import CalculationRun
from tests.results.conftest import make_candidate, make_participant


@pytest.fixture
def admin_user(db):
    User = get_user_model()
    return User.objects.create_superuser(
        username=f"admin-{uuid.uuid4().hex[:8]}",
        email=f"{uuid.uuid4().hex[:8]}@example.com",
        password="supersecret",
    )


def _login(client, admin_user):
    assert client.login(username=admin_user.username, password="supersecret")
    return client


def _changelist_url():
    return reverse("admin:periods_votingperiod_changelist")


def _change_url(period):
    return reverse("admin:periods_votingperiod_change", args=[period.pk])


def _make_period(status=VotingPeriod.Status.DRAFT, slug_prefix="admin"):
    return VotingPeriod.objects.create(
        slug=f"{slug_prefix}-{uuid.uuid4().hex[:8]}",
        title="Admin period",
        status=status,
    )


# --- inline rendering ----------------------------------------------------

@pytest.mark.django_db
def test_period_change_renders_candidate_and_config_inlines(client, admin_user):
    _login(client, admin_user)
    period = _make_period()
    response = client.get(_change_url(period))
    assert response.status_code == 200
    body = response.content.decode()
    assert "candidates" in body and "method_configurations" in body
    assert "candidates-TOTAL_FORMS" in body
    assert "method_configurations-TOTAL_FORMS" in body


@pytest.mark.django_db
def test_inlines_persist_period_scoped_snapshot_and_config(client, admin_user):
    _login(client, admin_user)
    period = _make_period()
    candidate = Candidate.objects.create(
        internal_reference=f"ref-{uuid.uuid4().hex[:12]}"
    )
    data = {
        "slug": period.slug,
        "title": period.title,
        "status": VotingPeriod.Status.DRAFT,
        "first_round_threshold": "1",
        "alternative_publication_threshold": "1",
        "created_at": period.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": period.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        # PeriodCandidate inline (FK related_name = "candidates")
        "candidates-TOTAL_FORMS": "1",
        "candidates-INITIAL_FORMS": "0",
        "candidates-MIN_NUM_FORMS": "0",
        "candidates-MAX_NUM_FORMS": "1000",
        "candidates-0-candidate": candidate.pk,
        "candidates-0-display_name": "Alpha",
        "candidates-0-surname_sort_key": "alpha",
        "candidates-0-status": PeriodCandidate.Status.ACTIVE,
        "candidates-0-biography": "",
        "candidates-0-source_url": "",
        "candidates-0-id": "",
        "candidates-0-period": period.pk,
        # MethodConfiguration inline (FK related_name = "method_configurations")
        "method_configurations-TOTAL_FORMS": "1",
        "method_configurations-INITIAL_FORMS": "0",
        "method_configurations-MIN_NUM_FORMS": "0",
        "method_configurations-MAX_NUM_FORMS": "1000",
        "method_configurations-0-method_code": "score",
        "method_configurations-0-enabled": "on",
        "method_configurations-0-configuration": '{"scale_min": 0, "scale_max": 7}',
        "method_configurations-0-algorithm_version": "1.0",
        "method_configurations-0-id": "",
        "method_configurations-0-period": period.pk,
    }
    response = client.post(_change_url(period), data)
    assert response.status_code == 302

    assert PeriodCandidate.objects.filter(
        period=period, candidate=candidate, display_name="Alpha"
    ).exists()
    mc = MethodConfiguration.objects.get(period=period, method_code="score")
    assert mc.configuration == {"scale_min": 0, "scale_max": 7}
    assert mc.enabled is True


# --- lifecycle status actions ---------------------------------------------

@pytest.mark.django_db
def test_lifecycle_action_updates_status(client, admin_user):
    _login(client, admin_user)
    period = _make_period(status=VotingPeriod.Status.DRAFT)
    response = client.post(
        _changelist_url(),
        {"action": "mark_open", "_selected_action": [str(period.pk)]},
    )
    assert response.status_code == 302
    period.refresh_from_db()
    assert period.status == VotingPeriod.Status.OPEN


@pytest.mark.parametrize(
    "action,status",
    [
        ("mark_scheduled", VotingPeriod.Status.SCHEDULED),
        ("mark_open", VotingPeriod.Status.OPEN),
        ("mark_closed", VotingPeriod.Status.CLOSED),
        ("mark_archived", VotingPeriod.Status.ARCHIVED),
    ],
)
@pytest.mark.django_db
def test_all_lifecycle_actions(action, status, client, admin_user):
    _login(client, admin_user)
    period = _make_period()
    response = client.post(
        _changelist_url(),
        {"action": action, "_selected_action": [str(period.pk)]},
    )
    assert response.status_code == 302
    period.refresh_from_db()
    assert period.status == status


# --- run recount now ------------------------------------------------------

def _open_period():
    return _make_period(status=VotingPeriod.Status.OPEN, slug_prefix="rec")


@pytest.mark.django_db
def test_run_recount_now_publishes_when_threshold_met(client, admin_user):
    _login(client, admin_user)
    period = _open_period()
    a = make_candidate(period, "Alpha")
    submit_ballot(
        period, make_participant(period), "plurality", "single", {"selected": str(a.id)}
    )

    response = client.post(
        _changelist_url(),
        {"action": "run_recount_now", "_selected_action": [str(period.pk)]},
    )
    assert response.status_code == 302

    run = CalculationRun.objects.get(period=period, method_code="plurality")
    assert run.is_published is True
    assert run.published_at is not None


@pytest.mark.django_db
def test_run_recount_now_reuses_unchanged_latest_run(client, admin_user):
    _login(client, admin_user)
    period = _open_period()
    a = make_candidate(period, "Alpha")
    submit_ballot(
        period, make_participant(period), "plurality", "single", {"selected": str(a.id)}
    )

    url = _changelist_url()
    for _ in range(2):
        response = client.post(
            url,
            {"action": "run_recount_now", "_selected_action": [str(period.pk)]},
        )
        assert response.status_code == 302

    # Unchanged inputs reuse the latest run rather than appending a new one.
    assert (
        CalculationRun.objects.filter(period=period, method_code="plurality").count()
        == 1
    )
