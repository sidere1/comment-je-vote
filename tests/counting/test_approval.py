"""Tests for the approval voting counting."""

import pytest

from counting.approval import approval_count


def test_simple_approval_winner():
    # a approved by 3, b by 2.
    result = approval_count([["a", "b"], ["a"], ["a"], ["b"]])
    assert result.winner == "a"
    assert result.valid_ballots == 4
    assert result.blank_ballots == 0


def test_approval_percentages_need_not_sum_to_100():
    result = approval_count([["a", "b"], ["a", "b"], ["a", "b"]])
    a = next(c for c in result.counts if c.candidate == "a")
    b = next(c for c in result.counts if c.candidate == "b")
    # 3 valid ballots; each candidate approved by all 3 -> 100% each.
    assert a.percentage == 100.0
    assert b.percentage == 100.0
    # sums to 200%, demonstrating they're independent.
    assert a.percentage + b.percentage == 200.0


def test_empty_approval_is_blank_and_excluded():
    result = approval_count([["a"], [], ["b"], []])
    assert result.blank_ballots == 2
    assert result.valid_ballots == 2
    a = next(c for c in result.counts if c.candidate == "a")
    # Denominator is valid (non-blank) ballots = 2.
    assert a.percentage == 50.0


def test_duplicate_approval_not_double_counted():
    result = approval_count([["a", "a", "a"]])
    a = next(c for c in result.counts if c.candidate == "a")
    assert a.count == 1


def test_all_blank_no_winner():
    result = approval_count([[], [], []])
    assert result.winner is None
    assert result.valid_ballots == 0
    assert result.blank_ballots == 3


def test_tie_for_winner():
    result = approval_count([["a"], ["b"], ["a"], ["b"], ["c"]])
    assert result.ranking.ordered_groups == [("a", "b"), ("c",)]
    assert result.ranking.ties is True


def test_empty_election():
    result = approval_count([])
    assert result.winner is None
    assert result.valid_ballots == 0
    assert result.denominator == 0
