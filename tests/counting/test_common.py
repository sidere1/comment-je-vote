"""Tests for the shared counting helpers and schemas."""

import pytest

from counting.common import build_ranking, percentage, total_votes
from counting.schemas import CandidateCount


def test_percentage_basic():
    assert percentage(30, 100) == 30.0
    assert percentage(1, 3) == pytest.approx(33.33)


def test_percentage_zero_denominator_returns_zero():
    assert percentage(50, 0) == 0.0


def test_build_ranking_groups_ties_descending():
    entries = [
        CandidateCount(candidate="a", count=2),
        CandidateCount(candidate="b", count=4),
        CandidateCount(candidate="c", count=2),
    ]
    ranking = build_ranking(entries)
    assert ranking.ordered_groups == [("b",), ("a", "c")]
    assert ranking.ties is True
    assert ranking.rank_of == {"b": 1, "a": 2, "c": 2}


def test_build_ranking_no_ties():
    entries = [
        CandidateCount(candidate="x", count=1),
        CandidateCount(candidate="y", count=3),
    ]
    ranking = build_ranking(entries)
    assert ranking.ordered_groups == [("y",), ("x",)]
    assert ranking.ties is False


def test_build_ranking_empty():
    ranking = build_ranking([])
    assert ranking.ordered_groups == []
    assert ranking.ties is False


def test_total_votes():
    entries = [
        CandidateCount(candidate="a", count=5),
        CandidateCount(candidate="b", count=7),
    ]
    assert total_votes(entries) == 12
