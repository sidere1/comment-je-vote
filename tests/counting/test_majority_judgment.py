"""Tests for majority-judgment counting.

Includes a faithful reproduction of the worked example in the reference
library's README so that this implementation is validated against an
independent published result.
"""

import pytest

from counting.majority_judgment import mj_count

# Worst-first ordering (index 0 = worst), as the engine requires.
GRADES = ["Reject", "Insufficient", "Fair", "Good", "VeryGood", "Excellent"]


def tallies_to_ballots(candidates, tallies, levels):
    """Build ``n`` judge ballots whose per-candidate grade multisets match
    the given tallies (one entry per candidate, ordered worst->best)."""
    n = sum(tallies[0])
    ballots = []
    for i in range(n):
        b = {}
        for candidate, tally in zip(candidates, tallies):
            acc = 0
            found = None
            for gi, cnt in enumerate(tally):
                if i < acc + cnt:
                    found = levels[gi]
                    break
                acc += cnt
            if found is not None:
                b[candidate] = found
        ballots.append(b)
    return ballots


def test_reference_readme_example_ranking():
    # https://github.com/MieuxVoter/majority-judgment-library-go README.
    candidates = ["A", "B", "C", "D", "E"]
    tallies = [
        [2, 2, 2, 2, 2],  # A
        [2, 1, 1, 1, 5],  # B -> best
        [2, 1, 1, 2, 4],  # C -> 2nd
        [2, 1, 5, 0, 2],  # D -> 3rd
        [2, 2, 2, 2, 2],  # E -> tied with A
    ]
    ballots = tallies_to_ballots(
        candidates, tallies, ["D", "C", "B", "A", "S"]
    )
    result = mj_count(ballots, ["D", "C", "B", "A", "S"], candidates=candidates)
    assert result.ranking.ordered_groups == [
        ("B",),
        ("C",),
        ("D",),
        ("A", "E"),
    ]
    assert result.ranking.ties is True
    assert result.winner == "B"


def test_low_median_of_symmetric_distribution():
    # [2,2,2,2,2] over 5 levels: the low median is the middle grade "B".
    ballots = tallies_to_ballots(["a"], [[2, 2, 2, 2, 2]], GRADES)
    result = mj_count(ballots, GRADES, candidates=["a"])
    cand = result.candidates[0]
    assert cand.median_grade_code == GRADES[2]
    assert cand.majority_value is not None


def test_ranks_by_median_not_average():
    # MJ judges first by the (low) median grade. Y holds a higher low
    # median than X, so Y ranks ahead regardless of average.
    x = [1, 2, 3, 2, 1, 1]
    y = [1, 1, 1, 2, 3, 2]
    ballots = tallies_to_ballots(["X", "Y"], [x, y], GRADES)
    result = mj_count(ballots, GRADES, candidates=["X", "Y"])
    rx = {c.candidate: c for c in result.candidates}
    assert rx["X"].median_grade_code == GRADES[2]  # Fair
    assert rx["Y"].median_grade_code == GRADES[3]  # Good
    # Higher median ranks first.
    assert result.ranking.ordered_groups[0][0] == "Y"


def test_not_average_judgment():
    # MJ ranks by the median grade, not by the computed average.
    ballots = tallies_to_ballots(
        ["M", "N"],
        [
            [2, 0, 3, 5, 0, 0],  # M: low median grade index 2
            [0, 0, 0, 5, 3, 2],  # N: low median grade index 3
        ],
        GRADES,
    )
    result = mj_count(ballots, GRADES, candidates=["M", "N"])
    rm = {c.candidate: c for c in result.candidates}
    # M's low median is grade index 2 (Fair), N's is index 3 (Good);
    # MJ ranks N first by its higher median.
    assert rm["M"].median_grade_code == GRADES[2]
    assert rm["N"].median_grade_code == GRADES[3]
    assert result.ranking.ordered_groups[0][0] == "N"


def test_ungraded_candidate_ranks_lowest():
    result = mj_count([{"a": "Excellent"}, {"a": "Good"}, {"a": "Good"}],
                      GRADES, candidates=["a", "b"])
    by = {c.candidate: c for c in result.candidates}
    assert by["b"].ungraded is True
    assert by["b"].median_grade_code is None
    assert by["b"].majority_value is None
    # b (ungraded) is in the last group, below a.
    assert result.ranking.ordered_groups == [("a",), ("b",)]


def test_blank_ballot_excluded_from_distributions():
    ballots = [{"a": "Good"}, {}, {"a": "Good"}]
    result = mj_count(ballots, GRADES, candidates=["a"])
    assert result.blank_ballots == 1
    assert result.total_ballots == 3
    assert result.candidates[0].total == 2  # blank added no grade


def test_candidate_universe_present_even_if_ungraded():
    result = mj_count([{"a": "Good"}], GRADES, candidates=["a", "b", "c"])
    assert [c.candidate for c in result.candidates] == ["a", "b", "c"]


def test_empty_election():
    result = mj_count([], GRADES)
    assert result.winner is None
    assert result.ranking.ordered_groups == []
    assert result.candidates == []


def test_terminal_tie_shared_rank():
    # Two candidates with exactly the same distribution share a rank.
    ballots = tallies_to_ballots(["P", "Q"], [[1, 1, 1, 1, 1, 1]] * 2, GRADES)
    result = mj_count(ballots, GRADES, candidates=["P", "Q"])
    assert result.ranking.ordered_groups == [("P", "Q")]
    assert result.ranking.ties is True
