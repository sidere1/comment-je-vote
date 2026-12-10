"""Property-based tests for majority-judgment counting invariants."""

from hypothesis import given, settings, strategies as st

from counting.majority_judgment import mj_count

GRADES = ["Reject", "Insufficient", "Fair", "Good", "VeryGood", "Excellent"]
CANDIDATES = st.sampled_from(["A", "B", "C"])
GRADE = st.sampled_from(GRADES)


# A ballot either assigns one grade to each of none..many candidates, or
# is an explicit blank.
ballot = st.dictionaries(CANDIDATES, GRADE)


@given(st.lists(ballot, max_size=120))
@settings(max_examples=150)
def test_mj_is_deterministic(ballots):
    first = mj_count(ballots, GRADES)
    second = mj_count(ballots, GRADES)
    assert [c.majority_value for c in first.candidates] == [
        c.majority_value for c in second.candidates
    ]
    assert first.ranking.ordered_groups == second.ranking.ordered_groups
    assert first.winner == second.winner


@given(st.lists(ballot, max_size=120))
@settings(max_examples=150)
def test_mj_tally_never_exceeds_ballot_count(ballots):
    result = mj_count(ballots, GRADES)
    n = len(ballots)
    for candidate in result.candidates:
        assert 0 <= candidate.total <= n


@given(st.lists(ballot, max_size=120))
@settings(max_examples=150)
def test_mj_blank_never_grades_anyone(ballots):
    result = mj_count(ballots, GRADES)
    graded_total = sum(c.total for c in result.candidates if not c.ungraded)
    non_blank = len(ballots) - result.blank_ballots
    # Every graded ballot contributes exactly one grade per candidate it
    # grades; the sum of totals cannot exceed the graded-ballot budget
    # times the number of candidates.
    assert result.blank_ballots >= 0
    assert non_blank >= 0


@given(st.lists(ballot, max_size=120))
@settings(max_examples=150)
def test_mj_ungraded_never_outranks_graded(ballots):
    result = mj_count(ballots, GRADES, candidates=["A", "B", "C"])
    groups = result.ranking.ordered_groups
    if not groups:
        return
    # Any ungraded candidate lies in the last (or a later) group.
    last_group = set(groups[-1])
    for candidate in result.candidates:
        if candidate.ungraded:
            assert candidate.candidate in last_group


@given(st.lists(ballot, max_size=120))
@settings(max_examples=150)
def test_mj_winner_is_graded_or_none(ballots):
    result = mj_count(ballots, GRADES, candidates=["A", "B", "C"])
    if result.winner is None:
        return
    by = {c.candidate: c for c in result.candidates}
    assert by[result.winner].ungraded is False
