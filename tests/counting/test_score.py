"""Tests for the score voting counting."""

import pytest

from counting.score import score_count


def test_average_score_basic():
    result = score_count([{"a": 5, "b": 3}, {"a": 4, "b": 1}, {"a": 3, "b": 2}])
    by = {r.candidate: r for r in result.candidates}
    # a: (5+4+3)/3 = 4 ; b: (3+1+2)/3 = 2
    assert by["a"].average == 4.0
    assert by["b"].average == 2.0
    assert by["a"].n_scores == 3
    assert by["a"].total == 12
    # Winner is the highest average.
    assert result.candidates[0].candidate == "a"


def test_unscored_not_zero():
    # Candidate b never scored -> average None, total 0, not treated as 0.
    # Pass the candidate universe so b appears explicitly.
    result = score_count(
        [{"a": 5}, {"a": 4}], candidates=["a", "b"]
    )
    by = {r.candidate: r for r in result.candidates}
    assert by["b"].average is None
    assert by["b"].n_scores == 0
    assert by["b"].total == 0
    # a ranked ahead of unscored b.
    assert result.candidates[0].candidate == "a"
    assert result.candidates[-1].candidate == "b"


def test_empty_ballot_is_blank():
    result = score_count([{"a": 3}, {}, {"a": 2}])
    assert result.blank_ballots == 1
    assert result.total_ballots == 3
    by = {r.candidate: r for r in result.candidates}
    assert by["a"].average == 2.5


def test_custom_scale_passed_through():
    result = score_count([{"a": 10}, {"a": 6}], scale_min=0, scale_max=10)
    by = {r.candidate: r for r in result.candidates}
    assert by["a"].average == 8.0
    assert result.scale_min == 0
    assert result.scale_max == 10


def test_all_blank_no_score_data():
    result = score_count([{}, {}])
    assert result.blank_ballots == 2
    assert result.candidates == []
    assert result.winning_total == 0


def test_tie_by_average_resolved_by_n_scores():
    # a and b both average 4; a has more scores.
    result = score_count([{"a": 4, "b": 4}, {"a": 4}, {"a": 4}, {"b": 4}])
    ranked = [r.candidate for r in result.candidates]
    assert ranked.index("a") < ranked.index("b")


def test_rounding():
    result = score_count([{"a": 5}, {"a": 4}, {"a": 4}])
    by = {r.candidate: r for r in result.candidates}
    assert by["a"].average == pytest.approx(4.33)
