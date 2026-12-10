"""Tests for ballot → canonical-input translation.

Covers per-method canonical shapes, blank vs. incomplete distinction, and
the no-blank rule for two-round.
"""

import pytest

from apps.ballots.translation import translate, TranslationResult
from tests.results.conftest import (
    make_candidate,
    make_participant,
    make_period,
    submit,
)


@pytest.mark.django_db
def test_plurality_translation_single_selection_per_ballot():
    period = make_period("plurality-t")
    a, b = make_candidate(period, "Alpha"), make_candidate(period, "Beta")
    p1, p2, p3 = (
        make_participant(period),
        make_participant(period),
        make_participant(period),
    )
    submit(period, p1, "plurality", entries=[{"pc": a, "selected": True}])
    submit(period, p2, "plurality", entries=[{"pc": b, "selected": True}])
    submit(period, p3, "plurality", is_blank=True)

    tr = translate(period, "plurality")
    assert isinstance(tr, TranslationResult)
    assert tr.ballots == [str(a.id), str(b.id), None]
    assert tr.stats == {"explicit_blank": 1, "valid": 2, "incomplete": 0, "invalid": 0}
    assert tr.candidates == [str(a.id), str(b.id)]


@pytest.mark.django_db
def test_plurality_incomplete_is_distinct_from_blank():
    period = make_period("blank-incomplete")
    a = make_candidate(period, "Alpha")
    p_blank = make_participant(period)
    p_inc = make_participant(period)
    submit(period, p_blank, "plurality", is_blank=True)
    # Non-blank ballot with no selection -> incomplete.
    submit(period, p_inc, "plurality", entries=[{"pc": a, "selected": False}])

    tr = translate(period, "plurality")
    # Canonically blank is None; incomplete is also None (no invented vote) ...
    assert tr.ballots == [None, None]
    # ... but the statistics keep them distinguishable.
    assert tr.stats["explicit_blank"] == 1
    assert tr.stats["incomplete"] == 1


@pytest.mark.django_db
def test_approval_translation_and_blank():
    period = make_period("approval-t")
    a, _b, c = (
        make_candidate(period, "A"),
        make_candidate(period, "B"),
        make_candidate(period, "C"),
    )
    p1, p2 = make_participant(period), make_participant(period)
    submit(period, p1, "approval", entries=[{"pc": a, "approved": True}, {"pc": c, "approved": True}])
    submit(period, p2, "approval", is_blank=True)
    tr = translate(period, "approval")
    assert tr.ballots == [[str(a.id), str(c.id)], []]
    assert tr.stats["valid"] == 1 and tr.stats["explicit_blank"] == 1


@pytest.mark.django_db
def test_irv_partial_ranking_preserved_by_rank():
    period = make_period("irv-t")
    a, b, c = make_candidate(period, "A"), make_candidate(period, "B"), make_candidate(period, "C")
    p = make_participant(period)
    # Deliberately stored out of order to prove rank drives the sequence.
    submit(
        period, p, "irv",
        entries=[
            {"pc": c, "rank": 3},
            {"pc": a, "rank": 1},
            {"pc": b, "rank": 2},
        ],
    )
    tr = translate(period, "irv")
    # b is unranked -> partial ranking stops at a, c is last ranked (rank 3).
    assert tr.ballots == [[str(a.id), str(b.id), str(c.id)]]


@pytest.mark.django_db
def test_mj_ungraded_entry_is_omitted_not_default_grade():
    period = make_period("mj-t")
    a, b = make_candidate(period, "A"), make_candidate(period, "B")
    p = make_participant(period)
    # b has no grade -> omitted from the mapping (ungraded, not lowest).
    submit(period, p, "majority_judgment", entries=[{"pc": a, "grade_code": "good"}])
    tr = translate(period, "majority_judgment")
    assert tr.ballots == [{str(a.id): "good"}]
    assert str(b.id) not in tr.ballots[0]


@pytest.mark.django_db
def test_score_blank_is_empty_mapping():
    period = make_period("score-t")
    a = make_candidate(period, "A")
    p1, p2 = make_participant(period), make_participant(period)
    submit(period, p1, "score", entries=[{"pc": a, "score": 4}])
    submit(period, p2, "score", is_blank=True)
    tr = translate(period, "score")
    assert tr.ballots == [{str(a.id): 4}, {}]


@pytest.mark.django_db
def test_two_round_has_no_blank_option():
    period = make_period("two-round-t")
    a, _b = make_candidate(period, "A"), make_candidate(period, "B")
    p_ok = make_participant(period)
    p_blank = make_participant(period)
    submit(period, p_ok, "two_round", stage_code="round_1", entries=[{"pc": a, "rank": 1, "selected": True}])
    submit(period, p_blank, "two_round", stage_code="round_1", is_blank=True)

    tr = translate(period, "two_round", "round_1")
    # The blank ballot is excluded entirely (not appended), counted incomplete.
    assert tr.ballots == [str(a.id)]
    assert tr.stats == {"explicit_blank": 0, "valid": 1, "incomplete": 1, "invalid": 0}


@pytest.mark.django_db
def test_two_round_via_service_uses_selected_field():
    """A two-round ballot submitted through the real service path (which
    stores ``selected`` via validation, not ``rank``) must translate to a
    valid vote for that candidate."""
    period = make_period("two-round-svc")
    period.status = "open"
    period.save()
    a = make_candidate(period, "A")
    p = make_participant(period)
    from apps.ballots.services import submit_ballot

    submit_ballot(period, p, "two_round", "round_1", {"selected": str(a.id)})
    tr = translate(period, "two_round", "round_1")
    assert tr.ballots == [str(a.id)]
    assert tr.stats["valid"] == 1


@pytest.mark.django_db
def test_translate_filters_by_stage():
    period = make_period("stage-t")
    a = make_candidate(period, "A")
    p = make_participant(period)
    submit(period, p, "two_round", stage_code="round_2", entries=[{"pc": a, "rank": 1, "selected": True}])
    tr_round2 = translate(period, "two_round", "round_2")
    tr_round1 = translate(period, "two_round", "round_1")
    assert tr_round2.ballots == [str(a.id)]
    assert tr_round1.ballots == []


@pytest.mark.django_db
def test_unknown_method_rejected():
    period = make_period("unknown-t")
    with pytest.raises(ValueError):
        translate(period, "not_a_method")
