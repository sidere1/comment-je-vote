"""Property-based tests for Condorcet analysis invariants."""

from hypothesis import given, settings, strategies as st

from counting.condorcet import condorcet_count

CANDIDATES = st.sampled_from(["A", "B", "C", "D"])
ranked_ballot = st.lists(CANDIDATES, max_size=4, unique=True)


@given(st.lists(ranked_ballot, max_size=100))
@settings(max_examples=150)
def test_pair_counts_are_consistent(ballots):
    result = condorcet_count(ballots, candidates=["A", "B", "C", "D"])
    n = len(ballots)
    for p in result.matrix:
        assert p.a_over_b + p.b_over_a + p.incomparable == n
        assert p.usable == p.a_over_b + p.b_over_a
        assert p.covered == (p.usable > 0)
        assert 0 <= p.a_over_b <= n
        assert 0 <= p.b_over_a <= n


@given(st.lists(ranked_ballot, max_size=100))
@settings(max_examples=150)
def test_coverage_in_unit_interval(ballots):
    result = condorcet_count(ballots, candidates=["A", "B", "C", "D"])
    if result.coverage is None:
        assert len(ballots) == 0 or not result.candidates
    else:
        assert 0.0 <= result.coverage <= 1.0


@given(st.lists(ranked_ballot, max_size=100))
@settings(max_examples=150)
def test_winner_defeats_everyone_when_present(ballots):
    result = condorcet_count(ballots, candidates=["A", "B", "C", "D"])
    if result.condorcet_winner is None:
        return
    w = result.condorcet_winner
    for p in result.matrix:
        if p.candidate_a == w:
            assert p.a_over_b > p.b_over_a
        elif p.candidate_b == w:
            assert p.b_over_a > p.a_over_b


@given(st.lists(ranked_ballot, max_size=100))
@settings(max_examples=150)
def test_smith_set_is_subset_of_candidates(ballots):
    result = condorcet_count(ballots, candidates=["A", "B", "C", "D"])
    all_candidates = set(result.candidates)
    assert result.smith_set <= all_candidates


@given(st.lists(ranked_ballot, max_size=100))
@settings(max_examples=150)
def test_deterministic(ballots):
    first = condorcet_count(ballots, candidates=["A", "B", "C", "D"])
    second = condorcet_count(ballots, candidates=["A", "B", "C", "D"])
    assert first.condorcet_winner == second.condorcet_winner
    assert first.smith_set == second.smith_set
    assert [(p.a_over_b, p.b_over_a) for p in first.matrix] == [
        (p.a_over_b, p.b_over_a) for p in second.matrix
    ]
