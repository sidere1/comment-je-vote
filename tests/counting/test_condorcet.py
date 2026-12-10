"""Tests for the Condorcet pairwise analysis."""

from counting.condorcet import condorcet_count

C = ["A", "B", "C"]


def test_simple_condorcet_winner():
    # A beats both B and C pairwise.
    ballots = [["A", "B", "C"], ["A", "C"], ["B", "A", "C"], ["A", "B"]]
    result = condorcet_count(ballots)
    assert result.condorcet_winner == "A"
    assert result.smith_set == frozenset({"A"})
    assert result.has_majority_cycle is False


def test_pairwise_counts_and_incomparables():
    # 4 ballots. For pair (A, C): ballots preferring A over C vs. others.
    ballots = [["A", "B", "C"], ["C", "B"], ["A", "C"], []]
    result = condorcet_count(ballots, candidates=C)
    ac = next(p for p in result.matrix
              if {p.candidate_a, p.candidate_b} == {"A", "C"})
    # Ballot1 A>C, ballot2 C>A but B first (still ranks C over A? ballot2
    # = [C, B] so A absent -> incomparable for pair(A,C)), ballot3 A>C,
    # ballot4 blank.
    assert ac.a_over_b == 2  # ballots 1 and 3
    assert ac.b_over_a == 0  # no ballot ranked C above A
    assert ac.incomparable == 2  # ballots 2 and 4
    assert ac.total_ballots == 4


def test_coverage_uses_all_pairs_and_ballots():
    ballots = [["A", "B"], ["A", "B", "C"]]
    result = condorcet_count(ballots)
    # Pairs: (A,B),(A,C),(B,C) = 3 pairs * 2 ballots = 6 slots.
    # A,B: both ballots -> 2 usable. A,C: only ballot2 ranks both -> 1.
    # B,C: only ballot2 ranks both -> 1.
    assert result.usable_comparisons == 4
    assert result.coverage is not None
    assert result.coverage == 4 / 6


def test_no_condorcet_winner_majority_cycle():
    # Classic 3-cycle: A>B, B>C, C>A, each by a strict majority.
    ballots = [
        ["A", "B", "C"],
        ["A", "B", "C"],
        ["B", "C", "A"],
        ["B", "C", "A"],
        ["C", "A", "B"],
    ]
    result = condorcet_count(ballots)
    assert result.condorcet_winner is None
    assert result.smith_set == frozenset({"A", "B", "C"})
    assert result.has_majority_cycle is True


def test_pairwise_tie_is_not_a_majority_cycle():
    # A and B tie pairwise; neither is a Condorcet winner but there is no
    # strict majority cycle (just a top tie).
    ballots = [["A"], ["B"], ["A"]]
    result = condorcet_count(ballots, candidates=C)
    assert result.condorcet_winner is None
    assert result.has_majority_cycle is False


def test_blank_ballots_provide_no_pairwise_info():
    ballots = [[], ["A", "B"], []]
    result = condorcet_count(ballots, candidates=C)
    assert result.blank_ballots == 2
    ab = next(p for p in result.matrix if p.candidate_a == "A"
              and p.candidate_b == "B")
    # Only the middle ballot establishes A>B.
    assert ab.a_over_b == 1
    assert ab.incomparable == 2


def test_unranked_candidate_provides_no_preference():
    # C appears on no ballot; it should not be inferred below anyone.
    ballots = [["A", "B"], ["B", "A"], ["A"]]
    result = condorcet_count(ballots, candidates=C)
    ac = next(p for p in result.matrix if p.candidate_a == "A"
              and p.candidate_b == "C")
    assert ac.a_over_b == 0
    assert ac.b_over_a == 0
    assert ac.incomparable == len(ballots)


def test_never_substitutes_other_method_winner():
    # Even when a clear plurality winner exists, Condorcet reports None if
    # that candidate does not defeat everyone pairwise.
    ballots = [["A", "B"], ["B", "A"], ["A", "B"], ["B", "A"]]
    result = condorcet_count(ballots, candidates=C)
    assert result.condorcet_winner is None
