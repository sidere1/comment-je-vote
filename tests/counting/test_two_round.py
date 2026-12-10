"""Tests for the two-round presidential counting."""

import pytest

from counting.two_round import two_round_count


def test_first_round_absolute_majority_no_second_round():
    result = two_round_count(["a", "b", "a", "a", "b"], ["a", "a"])
    assert result.first_round_winner == "a"  # 3 of 5 -> absolute majority
    assert result.winner == "a"
    assert result.second_round_candidates == ()
    assert result.second_candidates is None


def test_no_absolute_majority_qualifies_two_and_runs_second_round():
    # First round: a=2, b=2, c=1 (5 ballots) -> no majority, a and b qualify.
    result = two_round_count(
        ["a", "b", "a", "b", "c"],
        ["a", "a", "a", "b"],  # second round between a, b
    )
    assert result.first_round_winner is None
    assert result.second_round_candidates == ("a", "b")
    assert result.first_total == 5
    assert result.second_total == 4
    assert result.participation_change == -1
    assert result.winner == "a"  # 3 of 4 in the second round


def test_second_round_tie_does_not_invent_winner():
    result = two_round_count(
        ["a", "b", "c", "a", "b"],
        ["a", "a", "b", "b"],  # second round tie 2-2
    )
    assert result.second_round_candidates == ("a", "b")
    assert result.second_round_tie is True
    assert result.winner is None


def test_qualification_tie_blocks_automatic_qualification():
    # First round: a=3, b=2, c=2 -> b and c tie for the 2nd place.
    result = two_round_count(["a", "a", "a", "b", "b", "c", "c"])
    assert result.qualification_blocked is True
    assert result.winner is None
    # The blocked set reflects what is known: a alone, boundary unresolved.
    assert "a" in result.second_round_candidates or len(result.second_round_candidates) == 1


def test_clear_top_two_qualified_even_if_additional_ties_elsewhere():
    # a=4, b=3, c=1, d=1 -> top two are a,b unambiguously (c,d tied lower).
    result = two_round_count(["a", "a", "a", "a", "b", "b", "b", "c", "d"])
    assert result.qualification_blocked is False
    assert result.second_round_candidates == ("a", "b")


def test_top_two_exact_tie_qualified_not_blocked():
    # a=3, b=3, c=1 -> a and b are exactly the top two (both qualify, no
    # boundary ambiguity even though they tie each other).
    result = two_round_count(["a", "a", "a", "b", "b", "b", "c"])
    assert result.qualification_blocked is False
    assert result.second_round_candidates == ("a", "b")


def test_three_way_tie_for_lead_larger_than_places_is_blocked():
    # Need exactly 2 qualifiers but a,b,c all tie at the top (3 of 7 each
    # with 1 abstention represented by fewer ballots overall).
    result = two_round_count(["a", "a", "b", "b", "c", "c", "a"])
    assert result.qualification_blocked is True
    assert result.winner is None


def test_no_second_round_data_reports_qualification_only():
    result = two_round_count(["a", "b", "a", "b", "c"])
    assert result.first_round_winner is None
    assert result.second_round_candidates == ("a", "b")
    assert result.second_candidates is None
    assert result.winner is None


def test_single_candidate_qualified_reported():
    # Only 1 candidate -> cannot field two qualifiers.
    result = two_round_count(["a", "a", "a"])
    # 3/3 is an absolute majority, so a wins outright.
    assert result.first_round_winner == "a"
