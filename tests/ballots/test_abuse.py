"""Tests for Phase C4 abuse controls on ballot submission.

Covers the session-keyed rate limit (never IP — several people on one
device are not penalised), the hidden honeypot field (filled -> silent drop,
no ballot created), and the cache-backed monitoring counters.
"""

import pytest

from apps.ballots.abuse import (
    COUNTER_HONEYPOT,
    COUNTER_RATE_LIMITED,
    HONEYPOT_FIELD,
    bump_counter,
    read_counter,
)
from apps.ballots.models import Ballot
from tests.periods.conftest import make_candidate, make_period_open
from tests.results.conftest import make_participant

pytestmark = pytest.mark.django_db


# --- Rate limit (session-keyed, never IP) ----------------------------------

def _post(client, period, **extra):
    return client.post(f"/fr/{period.slug}/", **extra)


def test_first_vote_per_participant_never_blocked(client):
    period = make_period_open()
    a = make_candidate(period, "Alpha")

    resp = _post(
        client,
        period,
        data={
            "method": "plurality",
            "choices": str(a.id),
            HONEYPOT_FIELD: "",
        },
    )
    assert resp.status_code == 302
    assert Ballot.objects.filter(period=period).count() == 1


def test_rapid_submissions_blocked_but_not_ip_context(client, settings):
    # Tight window so a handful of POSTs trip the limiter.
    settings.BALLOT_RATELIMIT_RATE = "3/m"
    period = make_period_open()
    a = make_candidate(period, "Alpha")
    participant = make_participant(period)
    # Bind this participant to the client session so the key is participant
    # (not IP) and stable across POSTs.
    session = client.session
    session[f"cjv_participant:{period.pk}"] = str(participant.pk)
    session.save()

    payload = {
        "method": "approval",
        "approved": [str(a.id)],
        HONEYPOT_FIELD: "",
        "idempotency_key": session.session_key,
    }

    # First vote within the window is never blocked.
    resp = _post(client, period, data=payload)
    assert resp.status_code == 302

    # Flood with rapid repeat submissions (individually already-submitted,
    # but each still counts toward the window). The limiter eventually trips
    # and bumps the monitoring counter.
    for _ in range(20):
        _post(client, period, data=payload)

    assert read_counter(period, COUNTER_RATE_LIMITED) >= 1

    # The limiter key is the participant bound to the session, not the IP:
    # a different session (different participant key) does not share a bucket,
    # so a fresh participant is never blocked on its first vote even when the
    # first session has exhausted its window.
    from django.test import Client as DjangoClient

    other = DjangoClient()
    other_session = other.session
    other_participant = make_participant(period)
    other_session[f"cjv_participant:{period.pk}"] = str(other_participant.pk)
    other_session.save()
    oresp = other.post(
        f"/fr/{period.slug}/",
        data={
            "method": "plurality",
            "choices": str(a.id),
            HONEYPOT_FIELD: "",
            "idempotency_key": other_session.session_key,
        },
    )
    assert oresp.status_code == 302


# --- Honeypot ---------------------------------------------------------------

def test_honeypot_filled_drops_silently_no_ballot(client):
    period = make_period_open()
    a = make_candidate(period, "Alpha")

    resp = _post(
        client,
        period,
        data={
            "method": "plurality",
            "choices": str(a.id),
            HONEYPOT_FIELD: "spam-bot-value",
        },
    )
    # Silent drop: no redirect-to-success, no ballot, no recount.
    assert resp.status_code == 200
    assert Ballot.objects.filter(period=period).count() == 0
    assert read_counter(period, COUNTER_HONEYPOT) == 1


def test_honeypot_present_in_every_single_stage_form():
    from apps.ballots.forms import (
        ApprovalBallotForm,
        IRVBallotForm,
        MajorityJudgmentBallotForm,
        PluralityBallotForm,
        ScoreBallotForm,
        TwoRoundBallotForm,
    )

    from tests.results.conftest import make_candidate, make_period

    period = make_period()
    c = [make_candidate(period, "Alpha")]
    forms = [
        PluralityBallotForm(candidates=c, method_code="plurality"),
        ApprovalBallotForm(candidates=c, method_code="approval"),
        IRVBallotForm(candidates=c, method_code="irv"),
        ScoreBallotForm(candidates=c, method_code="score"),
        MajorityJudgmentBallotForm(candidates=c, method_code="majority_judgment"),
        TwoRoundBallotForm(candidates=c, method_code="two_round"),
    ]
    for form in forms:
        assert HONEYPOT_FIELD in form.fields


# --- Monitoring counters ----------------------------------------------------

def test_monitoring_counters_cache_backed():
    period = make_period_open()
    assert read_counter(period, COUNTER_HONEYPOT) == 0
    assert read_counter(period, COUNTER_RATE_LIMITED) == 0

    bump_counter(period, COUNTER_HONEYPOT)
    bump_counter(period, COUNTER_HONEYPOT)
    bump_counter(period, COUNTER_RATE_LIMITED)

    assert read_counter(period, COUNTER_HONEYPOT) == 2
    assert read_counter(period, COUNTER_RATE_LIMITED) == 1

    # No PII: counters are just integers.
    assert isinstance(read_counter(period, COUNTER_HONEYPOT), int)
