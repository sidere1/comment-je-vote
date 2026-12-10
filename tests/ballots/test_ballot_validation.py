"""Tests for pure ballot validation (``apps.ballots.validation``)."""

import pytest

from apps.ballots.validation import (
    BallotValidationError,
    validate,
    MAJORITY_JUDGMENT,
    SCORE,
)

MJ_CONFIG = {"grade_levels": ["reject", "poor", "fair", "good", "excellent"]}
SCORE_CONFIG = {"scale_min": 0, "scale_max": 5}


def ids(*candidates):
    return [str(c) for c in candidates]


# --- plurality -----------------------------------------------------------


def test_plurality_exactly_one():
    c = "c1"
    v = validate("plurality", ids(c), {"selected": c})
    assert v.is_blank is False
    assert v.entries == {c: {"selected": True}}


def test_plurality_blank_explicit():
    v = validate("plurality", ids("c1", "c2"), {"selected": None, "blank": True})
    assert v.is_blank is True
    assert v.entries == {}


def test_plurality_missing_selection_is_incomplete():
    with pytest.raises(BallotValidationError) as ei:
        validate("plurality", ids("c1"), {"selected": None})
    assert ei.value.code == "incomplete"


def test_plurality_unknown_candidate_rejected():
    with pytest.raises(BallotValidationError) as ei:
        validate("plurality", ids("c1"), {"selected": "nope"})
    assert ei.value.code == "unknown_candidate"


# --- approval ------------------------------------------------------------


def test_approval_zero_is_blank():
    v = validate("approval", ids("c1", "c2"), {"approved": []})
    assert v.is_blank is True


def test_approval_multi():
    v = validate("approval", ids("c1", "c2"), {"approved": ["c1", "c2"]})
    assert v.is_blank is False
    assert set(v.entries) == {"c1", "c2"}
    assert all(e["approved"] is True for e in v.entries.values())


def test_approval_unknown_candidate_rejected():
    with pytest.raises(BallotValidationError):
        validate("approval", ids("c1"), {"approved": ["c1", "ghost"]})


# --- IRV -----------------------------------------------------------------


def test_irv_unique_positive_ranks():
    v = validate("irv", ids("c1", "c2", "c3"), {"rankings": {"c1": 1, "c2": 3}})
    assert v.entries["c1"] == {"rank": 1}
    assert v.entries["c2"] == {"rank": 3}  # gaps allowed


def test_irv_duplicate_rank_rejected():
    with pytest.raises(BallotValidationError) as ei:
        validate("irv", ids("c1", "c2"), {"rankings": {"c1": 1, "c2": 1}})
    assert ei.value.code == "duplicate_rank"


def test_irv_nonpositive_rank_rejected():
    with pytest.raises(BallotValidationError):
        validate("irv", ids("c1"), {"rankings": {"c1": 0}})


def test_irv_empty_without_blank_is_incomplete():
    with pytest.raises(BallotValidationError) as ei:
        validate("irv", ids("c1"), {"rankings": {}})
    assert ei.value.code == "incomplete"


def test_irv_blank_explicit():
    v = validate("irv", ids("c1"), {"rankings": {}, "blank": True})
    assert v.is_blank is True


def test_irv_partial_ranking_not_blank():
    v = validate("irv", ids("c1", "c2", "c3"), {"rankings": {"c1": 1}})
    assert v.is_blank is False


# --- score ---------------------------------------------------------------


def test_score_within_scale():
    v = validate(SCORE, ids("c1"), {"scores": {"c1": 3}}, config=SCORE_CONFIG)
    assert v.entries["c1"] == {"score": 3}
    assert v.is_blank is False


def test_score_out_of_range_rejected():
    with pytest.raises(BallotValidationError) as ei:
        validate(SCORE, ids("c1"), {"scores": {"c1": 99}}, config=SCORE_CONFIG)
    assert ei.value.code == "invalid_score"


def test_score_ungraded_candidate_not_in_entries():
    v = validate(SCORE, ids("c1", "c2"), {"scores": {"c1": 4}}, config=SCORE_CONFIG)
    assert "c2" not in v.entries  # un-scored, not zero


def test_score_empty_without_blank_is_incomplete():
    with pytest.raises(BallotValidationError):
        validate(SCORE, ids("c1"), {"scores": {}}, config=SCORE_CONFIG)


def test_score_partial_not_blank():
    v = validate(SCORE, ids("c1", "c2"), {"scores": {"c1": 1}}, config=SCORE_CONFIG)
    assert v.is_blank is False


# --- majority judgment ---------------------------------------------------


def test_mj_configured_grade_ok():
    v = validate(
        MAJORITY_JUDGMENT,
        ids("c1"),
        {"grades": {"c1": "good"}},
        config=MJ_CONFIG,
    )
    assert v.entries["c1"] == {"grade_code": "good"}


def test_mj_unknown_grade_rejected():
    with pytest.raises(BallotValidationError) as ei:
        validate(
            MAJORITY_JUDGMENT,
            ids("c1"),
            {"grades": {"c1": "mega"}},
            config=MJ_CONFIG,
        )
    assert ei.value.code == "invalid_grade"


def test_mj_ungraded_not_lowest():
    v = validate(
        MAJORITY_JUDGMENT, ids("c1", "c2"), {"grades": {"c1": "good"}}, config=MJ_CONFIG
    )
    assert "c2" not in v.entries  # un-graded is not the lowest grade


# --- two_round -----------------------------------------------------------


def test_two_round_requires_selection():
    v = validate("two_round", ids("c1"), {"selected": "c1"})
    assert v.is_blank is False
    assert v.entries == {"c1": {"selected": True}}


def test_two_round_no_blank_option():
    with pytest.raises(BallotValidationError):
        validate("two_round", ids("c1"), {"selected": None, "blank": True})


# --- generic -------------------------------------------------------------


def test_unknown_method_rejected():
    with pytest.raises(BallotValidationError):
        validate("instant_runoff", ids("c1"), {})


def test_irv_rank_must_be_int_not_bool():
    with pytest.raises(BallotValidationError):
        validate("irv", ids("c1"), {"rankings": {"c1": True}})
