"""Tests for the ballot submission service and session participant binding."""

import pytest

from apps.ballots.models import Ballot, BallotEntry
from apps.ballots.services import (
    BallotAlreadySubmitted,
    BallotSubmissionsClosed,
    submit_ballot,
)
from apps.ballots.validation import BallotValidationError
from apps.participants.services import (
    current_participant,
    obtain_participant,
)
from tests.ballots.conftest import make_candidate, make_participant, make_period


# --- participant / session -----------------------------------------------


def _request_factory():
    class _Session(dict):
        def load(self):
            pass

        def save(self):
            pass

    class _Request:
        def __init__(self, session):
            self.session = session

    return _Request(_Session())


@pytest.mark.django_db
def test_obtain_participant_binds_to_session():
    period = make_period()
    req = _request_factory()
    p1 = obtain_participant(period, req)
    p2 = obtain_participant(period, req)
    assert p1 == p2  # same identity across calls
    assert p1.period == period
    assert current_participant(period, req) == p1


@pytest.mark.django_db
def test_participants_scoped_per_period():
    period_a, period_b = make_period("per-a"), make_period("per-b")
    req = _request_factory()
    pa = obtain_participant(period_a, req)
    pb = obtain_participant(period_b, req)
    assert pa != pb
    assert current_participant(period_a, req) == pa
    assert current_participant(period_b, req) == pb


# --- submission -----------------------------------------------------------


@pytest.mark.django_db
def test_submit_plurality_persists_ballot_and_entry():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    ballot, created = submit_ballot(
        period, p, "plurality", "single", {"selected": str(a.id)}
    )
    assert created is True
    assert ballot.method_code == "plurality"
    assert ballot.is_blank is False
    entry = BallotEntry.objects.get(ballot=ballot)
    assert str(entry.period_candidate_id) == str(a.id)
    assert entry.selected is True


@pytest.mark.django_db
def test_submit_plurality_blank():
    period = make_period()
    make_candidate(period, "Alpha")
    p = make_participant(period)
    ballot, _ = submit_ballot(
        period, p, "plurality", "single", {"selected": None, "blank": True}
    )
    assert ballot.is_blank is True
    assert not ballot.entries.exists()


@pytest.mark.django_db
def test_one_ballot_per_slot_rejects_second():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    submit_ballot(period, p, "plurality", "single", {"selected": str(a.id)})
    with pytest.raises(BallotAlreadySubmitted):
        submit_ballot(period, p, "plurality", "single", {"selected": str(a.id)})


@pytest.mark.django_db
def test_idempotency_retry_returns_original():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    ballot1, created1 = submit_ballot(
        period, p, "plurality", "single", {"selected": str(a.id)},
        idempotency_key="key-1",
    )
    ballot2, created2 = submit_ballot(
        period, p, "plurality", "single", {"selected": str(a.id)},
        idempotency_key="key-1",
    )
    assert created1 is True and created2 is False
    assert ballot1.pk == ballot2.pk
    assert Ballot.objects.count() == 1


@pytest.mark.django_db
def test_two_round_stage_isolation():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    submit_ballot(period, p, "two_round", "round_1", {"selected": str(a.id)})
    # Same participant may still vote in round_2.
    ballot2, created2 = submit_ballot(
        period, p, "two_round", "round_2", {"selected": str(a.id)}
    )
    assert created2 is True
    assert ballot2.stage_code == "round_2"


@pytest.mark.django_db
def test_two_round_no_blank_rejected():
    period = make_period()
    make_candidate(period, "Alpha")
    p = make_participant(period)
    with pytest.raises(BallotValidationError):
        submit_ballot(
            period, p, "two_round", "round_1", {"selected": None, "blank": True}
        )


@pytest.mark.django_db
def test_invalid_score_rejected_and_not_persisted():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    with pytest.raises(BallotValidationError):
        submit_ballot(period, p, "score", "single", {"scores": {str(a.id): 99}})
    assert Ballot.objects.filter(period=period).count() == 0


@pytest.mark.django_db
def test_closed_period_rejects_ballots():
    period = make_period(status="closed")
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    with pytest.raises(BallotSubmissionsClosed):
        submit_ballot(period, p, "plurality", "single", {"selected": str(a.id)})


@pytest.mark.django_db
def test_submitted_ballot_is_immutable_via_public_service():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    ballot, _ = submit_ballot(period, p, "plurality", "single", {"selected": str(a.id)})
    # There is no update pathway; the stored shape must stay stable.
    entry = BallotEntry.objects.get(ballot=ballot)
    assert entry.selected is True
    assert BallotEntry.objects.filter(ballot=ballot).count() == 1


@pytest.mark.django_db
def test_score_uses_configured_scale():
    period = make_period()
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    # Configure a wider scale (0..10).
    from apps.counting.models import MethodConfiguration

    MethodConfiguration.objects.create(
        period=period,
        method_code="score",
        configuration={"scale_min": 0, "scale_max": 10},
    )
    ballot, _ = submit_ballot(
        period, p, "score", "single", {"scores": {str(a.id): 9}}
    )
    entry = BallotEntry.objects.get(ballot=ballot)
    assert entry.score == 9
