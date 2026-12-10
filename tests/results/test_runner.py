"""Integration tests for the counting runner (``apps.results.services``).

Covers reproducible result snapshots, the fixed-configuration invariant,
non-overwrite behaviour, and per-method end-to-end counting.
"""

import json

import pytest

from apps.results.fingerprints import (
    configuration_fingerprint,
    input_fingerprint,
)
from apps.results.models import CalculationRun
from apps.results.services import publish_calculation_run, run_count
from apps.counting.validation import default_configuration, normalise_configuration
from tests.results.conftest import (
    make_candidate,
    make_participant,
    make_period,
    submit,
)


@pytest.mark.django_db
def test_plurality_run_stores_snapshot_and_winner():
    period = make_period("plurality-run")
    a, _b = make_candidate(period, "Alpha"), make_candidate(period, "Beta")
    p1, p2 = make_participant(period), make_participant(period)
    submit(period, p1, "plurality", entries=[{"pc": a, "selected": True}])
    submit(period, p2, "plurality", entries=[{"pc": a, "selected": True}])

    run = run_count(period, "plurality")
    assert isinstance(run, CalculationRun)
    assert run.method_code == "plurality"
    assert run.is_published is False
    assert run.algorithm_version
    assert len(run.configuration_hash) == 64
    assert len(run.input_hash) == 64
    assert run.result_payload["method_code"] == "plurality"
    assert run.result_payload["outcome"]["winner"] == str(a.id)
    assert run.result_payload["outcome"]["valid_ballots"] == 2


@pytest.mark.django_db
def test_blank_and_incomplete_plurity_give_distinct_fingerprints():
    period = make_period("blank-vs-incomplete")
    a = make_candidate(period, "Alpha")
    p_blank, p_inc = make_participant(period), make_participant(period)
    submit(period, p_blank, "plurality", is_blank=True)
    # Same canonical ballots ([None]) but different stats.
    submit(period, p_inc, "plurality", entries=[{"pc": a, "selected": False}])

    h_blank = input_fingerprint("plurality", "single", [None, None], [str(a.id)],
                                {"explicit_blank": 2, "valid": 0, "incomplete": 0, "invalid": 0})
    h_inc = input_fingerprint("plurality", "single", [None, None], [str(a.id)],
                              {"explicit_blank": 1, "valid": 0, "incomplete": 1, "invalid": 0})
    assert h_blank != h_inc


@pytest.mark.django_db
def test_identical_inputs_reproduce_same_run_fields():
    period = make_period("repro")
    a, b = make_candidate(period, "Alpha"), make_candidate(period, "Beta")
    p1, p2 = make_participant(period), make_participant(period)
    submit(period, p1, "irv", entries=[{"pc": a, "rank": 1}, {"pc": b, "rank": 2}])
    submit(period, p2, "irv", entries=[{"pc": b, "rank": 1}, {"pc": a, "rank": 2}])

    run1 = run_count(period, "irv")
    run2 = run_count(period, "irv")
    assert run1.pk != run2.pk  # never overwrites
    assert run1.input_hash == run2.input_hash
    assert run1.configuration_hash == run2.configuration_hash
    assert run1.algorithm_version == run2.algorithm_version
    assert run1.result_payload == run2.result_payload


@pytest.mark.django_db
def test_non_overwrite_creates_historical_runs():
    period = make_period("non-overwrite")
    a, _b = make_candidate(period, "Alpha"), make_candidate(period, "Beta")
    p = make_participant(period)
    submit(period, p, "approval", entries=[{"pc": a, "approved": True}])
    run1 = run_count(period, "approval")
    run2 = run_count(period, "approval")
    assert CalculationRun.objects.filter(period=period, method_code="approval").count() == 2
    assert run1 != run2


@pytest.mark.django_db
def test_config_fingerprint_changes_when_config_changes():
    period = make_period("cfg-change")
    make_candidate(period, "Alpha")

    config_a = default_configuration("score")
    config_b = default_configuration("score")
    config_b["scale_max"] = 10
    h_a = configuration_fingerprint("score", normalise_configuration("score", config_a), "1.0.0")
    h_b = configuration_fingerprint("score", normalise_configuration("score", config_b), "1.0.0")
    assert h_a != h_b


@pytest.mark.django_db
def test_config_fingerprint_changes_when_algo_version_changes():
    h1 = configuration_fingerprint("irv", {"tie_handling": "shared"}, "1.0.0")
    h2 = configuration_fingerprint("irv", {"tie_handling": "shared"}, "1.1.0")
    assert h1 != h2


@pytest.mark.django_db
def test_score_run_uses_configured_scale():
    period = make_period("score-run")
    a, b = make_candidate(period, "Alpha"), make_candidate(period, "Beta")
    p = make_participant(period)
    submit(period, p, "score", entries=[{"pc": a, "score": 100}, {"pc": b, "score": 1}])
    run = run_count(period, "score")
    outcome = run.result_payload["outcome"]
    assert outcome["scale_max"] == 5  # default scale
    assert outcome["candidates"][0]["average"] == 100.0


@pytest.mark.django_db
def test_result_payload_is_json_serialisable():
    period = make_period("json-serialisable")
    a = make_candidate(period, "Alpha")
    p1, p2 = make_participant(period), make_participant(period)
    submit(period, p1, "irv", entries=[{"pc": a, "rank": 1}])
    submit(period, p2, "irv", entries=[{"pc": a, "rank": 1}])
    run = run_count(period, "irv")
    # No exception means every value is JSON-safe (no tuple keys leak).
    dumped = json.dumps(run.result_payload)
    assert isinstance(dumped, str)


@pytest.mark.django_db
def test_publish_marks_latest_and_unpublishes_older():
    period = make_period("publish")
    a = make_candidate(period, "Alpha")
    p = make_participant(period)
    submit(period, p, "approval", entries=[{"pc": a, "approved": True}])
    run1 = run_count(period, "approval", publish=True)
    run2 = run_count(period, "approval", publish=True)
    run1.refresh_from_db()
    run2.refresh_from_db()
    assert run1.is_published is False
    assert run2.is_published is True
    assert run2.published_at is not None


@pytest.mark.django_db
def test_publish_calculation_run_helper():
    period = make_period("publish-helper")
    _a = make_candidate(period, "Alpha")
    p = make_participant(period)
    submit(period, p, "plurality", is_blank=True)
    run1 = run_count(period, "plurality")
    run2 = run_count(period, "plurality")
    publish_calculation_run(run2)
    run1.refresh_from_db()
    run2.refresh_from_db()
    assert run2.is_published is True
    assert run1.is_published is False


@pytest.mark.django_db
def test_two_round_first_round_absolute_majority_wins():
    period = make_period("two-round-absmajority")
    a, b, c = make_candidate(period, "A"), make_candidate(period, "B"), make_candidate(period, "C")
    p1, p2, p3 = (make_participant(period), make_participant(period), make_participant(period))
    assert str(a.id) not in (str(b.id), str(c.id))
    for p in (p1, p2):
        submit(period, p, "two_round", stage_code="round_1", entries=[{"pc": a, "rank": 1, "selected": True}])
    submit(period, p3, "two_round", stage_code="round_1", entries=[{"pc": b, "rank": 1, "selected": True}])

    run = run_count(period, "two_round")
    outcome = run.result_payload["outcome"]
    # 2/3 votes is an absolute majority -> no second round.
    assert outcome["first_round_winner"] == str(a.id)
    assert outcome["winner"] == str(a.id)
    assert outcome["second_round_candidates"] == []


@pytest.mark.django_db
def test_two_round_no_ballots_yields_empty_outcome():
    period = make_period("two-round-empty")
    make_candidate(period, "A")
    run = run_count(period, "two_round")
    assert run.result_payload["outcome"] is None


@pytest.mark.django_db
def test_mj_run_reports_winner_from_ranks():
    """A quickly verifiable MJ outcome: A gets best grades, B gets worst."""
    period = make_period("mj-run")
    a = make_candidate(period, "Alpha")
    b = make_candidate(period, "Beta")
    p1, p2, p3 = (make_participant(period), make_participant(period), make_participant(period))
    for p in (p1, p2, p3):
        submit(period, p, "majority_judgment", entries=[
            {"pc": a, "grade_code": "excellent"},
            {"pc": b, "grade_code": "reject"},
        ])
    run = run_count(period, "majority_judgment")
    outcome = run.result_payload["outcome"]
    assert outcome["winner"] == str(a.id)
