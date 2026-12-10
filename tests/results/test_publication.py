"""Tests for the result publication policy (``apps.results.publication``)."""

import pytest
from apps.ballots.models import StageCode
from apps.results.publication import (
    enabled_method_codes,
    method_is_ready_for_publication,
    valid_ballot_count,
)
from tests.ballots.conftest import make_candidate, make_participant, make_period
from apps.periods.models import VotingPeriod

pytestmark = pytest.mark.django_db


def _submit(period, participant, method, stage, payload):
    from apps.ballots.services import submit_ballot

    return submit_ballot(period, participant, method, stage, payload)


def test_alternative_threshold_gates_publication():
    period = make_period()
    period.alternative_publication_threshold = 2
    period.first_round_threshold = 2
    period.save()
    a = make_candidate(period, "Alpha")
    p1 = make_participant(period)
    _submit(period, p1, "plurality", "single", {"selected": str(a.id)})

    # One valid ballot < threshold 2 => not ready.
    assert method_is_ready_for_publication(period, "plurality") is False
    assert valid_ballot_count(period, "plurality") == 1

    # Second participant reaches the threshold.
    p2 = make_participant(period)
    _submit(period, p2, "plurality", "single", {"selected": str(a.id)})
    assert valid_ballot_count(period, "plurality") == 2
    assert method_is_ready_for_publication(period, "plurality") is True


def test_blank_ballots_do_not_count_toward_threshold():
    period = make_period()
    period.alternative_publication_threshold = 1
    period.save()
    make_candidate(period, "Alpha")
    p1 = make_participant(period)
    _submit(period, p1, "plurality", "single", {"selected": None, "blank": True})

    assert valid_ballot_count(period, "plurality") == 0
    assert method_is_ready_for_publication(period, "plurality") is False


def test_two_round_gated_by_first_round_threshold():
    period = VotingPeriod.objects.create(
        slug="tr-gated", title="TR", status="open",
        first_round_threshold=2,
    )
    a = make_candidate(period, "Alpha")
    p1 = make_participant(period)
    _submit(period, p1, "two_round", StageCode.ROUND_1, {"selected": str(a.id)})

    assert method_is_ready_for_publication(period, "two_round") is False

    p2 = make_participant(period)
    _submit(period, p2, "two_round", StageCode.ROUND_1, {"selected": str(a.id)})
    assert method_is_ready_for_publication(period, "two_round") is True


def test_enabled_method_codes_default_all_and_honours_disable():
    period = make_period()
    codes = enabled_method_codes(period)
    assert "plurality" in codes and "two_round" in codes

    from apps.counting.models import MethodConfiguration

    MethodConfiguration.objects.create(
        period=period, method_code="score", enabled=False
    )
    codes = enabled_method_codes(period)
    assert "score" not in codes
    assert "plurality" in codes
