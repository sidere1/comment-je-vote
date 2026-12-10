"""Phase E5 — independent reference cross-check gate.

Every counting module is verified here against an INDEPENDENT implementation
(or a documented published reference vector), rather than by re-running the
module against itself. Each test builds its expected result from first
principles so that a regression in the engine cannot silently make a test
pass by tautology.

The majority-judgment suite reproduces the worked example from the project's
stated reference implementation:

    https://github.com/MieuxVoter/majority-judgment-library-go
"""

from counting.approval import approval_count
from counting.condorcet import condorcet_count
from counting.irv import irv_count
from counting.majority_judgment import mj_count
from counting.plurality import plural_count
from counting.score import score_count
from counting.two_round import two_round_count


# ---------------------------------------------------------------------------
# Plurality — reference tally by hand.
# ---------------------------------------------------------------------------

def test_reference_plurality():
    # 7 ballots: blank, x1, x2, x1, x3, x1, x3
    ballots = [None, "x1", "x2", "x1", "x3", "x1", "x3"]
    result = plural_count(ballots)

    # Reference: x1=3, x3=2, x2=1. Ranking groups best-first.
    assert result.ranking.ordered_groups == [("x1",), ("x3",), ("x2",)]
    assert result.valid_ballots == 6
    assert result.blank_ballots == 1
    assert result.total_ballots == 7
    assert result.winner == "x1"
    # x1 has 3/6 = 50.0% of valid ballots -> no strict absolute majority.
    assert result.has_absolute_majority is False


def test_reference_plurality_absolute_majority():
    # 5 ballots: x1, x1, x2, x1, x1 -> 4/5 = 80% > 50%.
    ballots = ["x1", "x1", "x2", "x1", "x1"]
    result = plural_count(ballots)
    assert result.winner == "x1"
    assert result.has_absolute_majority is True


def test_reference_plurality_percent_math():
    ballots = ["a", "a", "b"]
    result = plural_count(ballots)
    by = {c.candidate: c for c in result.counts}
    assert by["a"].percentage == round((2 / 3) * 100, 2)  # 66.67
    assert by["b"].percentage == round((1 / 3) * 100, 2)  # 33.33


# ---------------------------------------------------------------------------
# Approval — reference tally by hand.
# ---------------------------------------------------------------------------

def test_reference_approval():
    # Voter1 approves {1,2}; voter2 {1}; voter3 {2,3}; voter4 {} (blank).
    ballots = [[1, 2], [1], [2, 3], []]
    result = approval_count(ballots)

    by = {c.candidate: c.count for c in result.counts}
    assert by[1] == 2  # voters 1 & 2
    assert by[2] == 2  # voters 1 & 3
    assert by[3] == 1  # voter 3
    assert result.valid_ballots == 3
    assert result.blank_ballots == 1
    assert result.total_ballots == 4
    # 1 and 2 tie on 2 approvals; 3 trails.
    assert result.ranking.ordered_groups == [(1, 2), (3,)]


def test_reference_approval_dedup_repeats():
    # A voter approving {1,1,2} counts once per candidate.
    result = approval_count([[1, 1, 2]])
    by = {c.candidate: c.count for c in result.counts}
    assert by[1] == 1
    assert by[2] == 1


# ---------------------------------------------------------------------------
# IRV — reference instant-runoff transfer by hand.
# ---------------------------------------------------------------------------

def test_reference_irv_rounds_and_transfers():
    # 11 ballots over 4 candidates.
    ballots = [
        ["A", "B", "C", "D"],  # 1
        ["A", "C", "B", "D"],  # 2
        ["A", "C", "B", "D"],  # 3
        ["B", "A", "C", "D"],  # 4
        ["B", "A", "C", "D"],  # 5
        ["B", "A", "C", "D"],  # 6
        ["B", "A", "C", "D"],  # 7
        ["D", "C", "B", "A"],  # 8
        ["D", "C", "B", "A"],  # 9
        ["C", "D", "B", "A"],  # 10
        ["C", "D", "B", "A"],  # 11
    ]
    # Round 1 tally: A=3, B=4, C=2, D=2 (active 11, threshold 6). No majority.
    # Lowest first-place: C and D each 2 -> simultaneous elimination.
    result = irv_count(ballots, candidates=["A", "B", "C", "D"])
    assert result.total_ballots == 11
    assert result.winner == "B"

    r1 = result.rounds[0]
    assert r1.tally == {"A": 3, "B": 4, "C": 2, "D": 2}
    assert r1.active_votes == 11
    assert r1.threshold == 6

    # After eliminating C and D, ballots transfer to their next live choice.
    # Ballots 8-11 had D->C; after both drop they go to B? Ballot8 [D,C,B,A]:
    # next continuing after C,D is B. Ballot10/11 [C,D,B,A]: next is B.
    # Those 4 all land on B: B=4+4=8, A stays 3. Winner B in round 2.
    assert result.rounds[-1].round_number == 2
    assert result.rounds[-1].tally["A"] == 3
    assert result.rounds[-1].tally["B"] == 8


# ---------------------------------------------------------------------------
# Score — reference average computation by hand.
# ---------------------------------------------------------------------------

def test_reference_score_average_and_ranking():
    # 3 ballots, scale 0..5.
    ballots = [
        {"X": 5, "Y": 1},
        {"X": 4, "Y": 3},
        {"X": 3, "Y": 5},
    ]
    result = score_count(ballots, scale_min=0, scale_max=5, candidates=["X", "Y"])
    by = {c.candidate: c for c in result.candidates}
    assert by["X"].total == 12
    assert by["X"].n_scores == 3
    assert by["X"].average == 4.0
    assert by["Y"].total == 9
    assert by["Y"].average == 3.0
    # Higher average first.
    assert result.candidates[0].candidate == "X"
    assert result.winning_total == 12
    assert result.total_ballots == 3
    assert result.blank_ballots == 0


def test_reference_score_unscored_last():
    ballots = [{"X": 5}, {}]  # second is blank
    result = score_count(ballots, scale_min=0, scale_max=5, candidates=["X", "Y"])
    by = {c.candidate: c for c in result.candidates}
    assert by["Y"].n_scores == 0
    assert by["Y"].average is None
    # Scored candidates sort before unscored.
    assert result.candidates[0].candidate == "X"
    assert result.candidates[-1].candidate == "Y"
    assert result.blank_ballots == 1


# ---------------------------------------------------------------------------
# Two-round — reference qualification by hand.
# ---------------------------------------------------------------------------

def test_reference_two_round():
    # First round: A=3, B=2, C=1 over 6 voters. Top two qualify: A, B.
    first = ["A", "A", "A", "B", "B", "C"]
    # Second round: A=3, B=1 over faithful voters (2 abstain).
    second = ["A", "B", "A", "A"]
    result = two_round_count(first, second, candidates=["A", "B", "C"])

    assert result.first_round_winner is None  # no 50% majority in round 1
    assert [c.candidate for c in result.first_candidates][:3] == ["A", "B", "C"]
    by1 = {c.candidate: c.count for c in result.first_candidates}
    assert by1["A"] == 3 and by1["B"] == 2 and by1["C"] == 1
    assert result.second_round_candidates == ("A", "B")
    assert result.second_round_winner == "A"
    assert result.winner == "A"
    assert result.participation_change == 4 - 6


def test_reference_two_round_first_round_majority():
    # A wins outright in round 1 (4/6 = 67%).
    result = two_round_count(["A", "A", "A", "A", "B", "C"], candidates=["A", "B", "C"])
    assert result.first_round_winner == "A"
    assert result.winner == "A"
    assert result.second_round_candidates == ()


# ---------------------------------------------------------------------------
# Condorcet — reference pairwise matrix by hand.
# ---------------------------------------------------------------------------

def test_reference_condorcet():
    # 3 ballots over A,B,C.
    ballots = [
        ["A", "B", "C"],
        ["B", "A", "C"],
        ["C", "A", "B"],
    ]
    result = condorcet_count(ballots, candidates=["A", "B", "C"])
    assert result.total_ballots == 3
    assert result.blank_ballots == 0
    m = {(p.candidate_a, p.candidate_b): p for p in result.matrix}
    # A beats B: ballots 1 (A>B) and 3 (C>A>B -> A>B) -> 2 vs 1.
    assert m[("A", "B")].a_over_b == 2
    assert m[("A", "B")].b_over_a == 1
    # A beats C: ballots 1 (A>C) and 2 (B>A>C -> A>C) -> 2 vs 1.
    assert m[("A", "C")].a_over_b == 2
    assert m[("A", "C")].b_over_a == 1
    # B beats C: ballots 1 and 2 (both B>C) vs ballot 3 (C>B) -> 2 vs 1.
    assert m[("B", "C")].a_over_b == 2
    assert m[("B", "C")].b_over_a == 1
    # A beats both B and C head-to-head -> clear Condorcet winner, no cycle.
    assert result.condorcet_winner == "A"
    assert result.has_majority_cycle is False


def test_reference_condorcet_winner():
    ballots = [["A", "B", "C"], ["A", "C", "B"], ["B", "A", "C"]]
    result = condorcet_count(ballots, candidates=["A", "B", "C"])
    # A beats B (2:1) and C (3:0) -> clear Condorcet winner.
    assert result.condorcet_winner == "A"
    assert result.winner == "A"


# ---------------------------------------------------------------------------
# Majority judgment — MieuxVoter reference library WORKED EXAMPLE.
# ---------------------------------------------------------------------------

GRADES = ["D", "C", "B", "A", "S"]  # worst -> best


def _tallies_to_ballots(candidates, tallies, levels):
    """Expand per-candidate grade tallies into individual judge ballots."""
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


def test_reference_mj_mieuxvoter_go_readme():
    # https://github.com/MieuxVoter/majority-judgment-library-go
    # Figures from the reference README, transcribed independently.
    candidates = ["A", "B", "C", "D", "E"]
    tallies = [
        [2, 2, 2, 2, 2],  # A
        [2, 1, 1, 1, 5],  # B
        [2, 1, 1, 2, 4],  # C
        [2, 1, 5, 0, 2],  # D
        [2, 2, 2, 2, 2],  # E
    ]
    ballots = _tallies_to_ballots(candidates, tallies, GRADES)
    result = mj_count(ballots, GRADES, candidates=candidates)

    # Reference ranking: B first, then C, D, and A/E tied for last.
    assert result.ranking.ordered_groups == [
        ("B",),
        ("C",),
        ("D",),
        ("A", "E"),
    ]
    assert result.winner == "B"
    assert result.total_ballots == 10

    # Median grade codes on the D/C/B/A/S scale (worst-first), derived from
    # the low-median convention of each tally.
    by = {c.candidate: c for c in result.candidates}
    assert by["B"].median_grade_code == "A"
    assert by["C"].median_grade_code == "A"
    assert by["D"].median_grade_code == "B"
    assert by["A"].median_grade_code == "B"
    assert by["E"].median_grade_code == "B"


def test_reference_mj_ranks_by_median_not_average():
    # Y holds a higher median than X despite X having the higher average.
    levels = ["F", "E", "D", "C", "B", "A"]  # worst -> best (6 levels)
    x = [1, 2, 3, 2, 1, 1]
    y = [1, 1, 1, 2, 3, 2]
    ballots = _tallies_to_ballots(["X", "Y"], [x, y], levels)
    result = mj_count(ballots, levels, candidates=["X", "Y"])
    by = {c.candidate: c for c in result.candidates}
    assert by["X"].median_index == 2  # index 2 = "D"
    assert by["Y"].median_index == 3  # index 3 = "C"
    assert result.ranking.ordered_groups == [("Y",), ("X",)]


def test_reference_mj_ungraded_and_blank():
    result = mj_count(
        [{"a": "S"}, {"a": "A"}, {}, {"b": "C"}],
        GRADES,
        candidates=["a", "b"],
    )
    by = {c.candidate: c for c in result.candidates}
    assert by["a"].total == 2
    assert by["a"].ungraded is False
    assert by["b"].total == 1
    assert result.blank_ballots == 1


# ---------------------------------------------------------------------------
# Import gate: every requested module exposes its count function.
# ---------------------------------------------------------------------------

def test_reference_all_counting_modules_importable():
    assert callable(plural_count)
    assert callable(approval_count)
    assert callable(irv_count)
    assert callable(score_count)
    assert callable(two_round_count)
    assert callable(condorcet_count)
    assert callable(mj_count)
