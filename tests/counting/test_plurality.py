"""Tests for the plurality (first-past-the-post) counting."""

import pytest

from counting.plurality import plural_count


def test_simple_plurality_winner():
    result = plural_count(["a", "b", "a", "a", "b"])
    assert result.winner == "a"
    assert result.valid_ballots == 5
    assert result.blank_ballots == 0
    assert result.total_ballots == 5
    # Winner has 3 of 5 valid ballots -> strict majority.
    assert result.has_absolute_majority is True


def test_winner_without_majority():
    # 3 candidates, winner has 2 of 5 -> no absolute majority.
    result = plural_count(["a", "b", "c", "a", "b"])
    assert result.winner == "a"
    assert result.has_absolute_majority is False


def test_exact_half_is_not_majority():
    # 4 valid ballots, winner has 2 -> exactly half, not a strict majority.
    result = plural_count(["a", "a", "b", "b"])
    assert result.winner == "a"
    assert result.has_absolute_majority is False


def test_blank_ballots_excluded_and_counted():
    result = plural_count(["a", None, "a", None, "b", None])
    assert result.blank_ballots == 3
    assert result.valid_ballots == 3
    assert result.total_ballots == 6
    assert result.winner == "a"
    # Blank does not enter ranking and does not water down percentages.
    a = next(c for c in result.counts if c.candidate == "a")
    assert a.count == 2
    assert a.percentage == pytest.approx(66.67)
    assert result.has_absolute_majority is True  # 2 of 3 valid


def test_all_blank_no_winner():
    result = plural_count([None, None])
    assert result.winner is None
    assert result.valid_ballots == 0
    assert result.blank_ballots == 2
    assert result.has_absolute_majority is None


def test_tie_for_winner():
    result = plural_count(["a", "b", "a", "b", "c"])
    # a and b tied at 2; deterministic tie-group order is alphabetic.
    assert result.ranking.ordered_groups == [("a", "b"), ("c",)]
    assert result.ranking.ties is True
    # Either leading candidate is returned.
    assert result.winner in ("a", "b")


def test_empty_election():
    result = plural_count([])
    assert result.winner is None
    assert result.counts == []
    assert result.valid_ballots == 0
