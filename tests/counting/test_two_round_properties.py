"""Property-based tests for two-round counting invariants."""

from hypothesis import given, settings, strategies as st

from counting.two_round import two_round_count

CANDIDATES = st.sampled_from(["A", "B", "C", "D"])


@given(st.lists(CANDIDATES, max_size=120))
@settings(max_examples=150)
def test_first_round_counts_never_exceed_ballots(first):
    result = two_round_count(first, candidates=["A", "B", "C", "D"])
    n = len(first)
    assert result.first_total == n
    for c in result.first_candidates:
        assert 0 <= c.count <= n


@given(st.lists(CANDIDATES, max_size=120))
@settings(max_examples=150)
def test_determinism(first):
    a = two_round_count(first, candidates=["A", "B", "C", "D"])
    b = two_round_count(first, candidates=["A", "B", "C", "D"])
    assert a.winner == b.winner
    assert a.qualification_blocked == b.qualification_blocked
    assert a.second_round_candidates == b.second_round_candidates


@given(
    st.lists(CANDIDATES, max_size=120),
    st.lists(st.sampled_from(["A", "B"]), max_size=120),
)
@settings(max_examples=150)
def test_second_round_counts_within_qualifiers(first, second):
    result = two_round_count(first, second, candidates=["A", "B", "C", "D"])
    if result.second_candidates is not None:
        assert len(result.second_round_candidates) == 2
        for c in result.second_candidates:
            assert c.candidate in result.second_round_candidates
            assert c.count <= len(second)
        assert result.second_total == len(second)


@given(st.lists(CANDIDATES, max_size=120))
@settings(max_examples=150)
def test_winner_is_none_when_blocked(first):
    result = two_round_count(first, candidates=["A", "B", "C", "D"])
    if result.qualification_blocked:
        assert result.winner is None
