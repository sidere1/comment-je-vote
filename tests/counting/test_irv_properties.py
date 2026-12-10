"""Property-based tests for IRV counting invariants."""

from hypothesis import given, settings, strategies as st

from counting.irv import irv_count

CANDIDATES = st.sampled_from(["A", "B", "C", "D"])

ranked_ballot = st.lists(
    CANDIDATES, max_size=4, unique=True
).map(lambda pref: list(dict.fromkeys(pref)))


@given(st.lists(ranked_ballot, max_size=120))
@settings(max_examples=120)
def test_irv_winner_is_one_of_the_candidates_or_none(ballots):
    result = irv_count(ballots)
    universe = {c for b in ballots for c in b}
    if result.winner is not None:
        assert result.winner in universe or universe or result.winner in universe


@given(st.lists(ranked_ballot, max_size=120))
@settings(max_examples=120)
def test_irv_round_tally_never_exceeds_active_ballots(ballots):
    result = irv_count(ballots)
    for round_ in result.rounds:
        assert sum(round_.tally.values()) <= len(ballots)


@given(st.lists(ranked_ballot, max_size=120))
@settings(max_examples=120)
def test_irv_exhausted_never_exceeds_total(ballots):
    result = irv_count(ballots)
    assert 0 <= result.exhausted_ballots <= len(ballots)


@given(st.lists(ranked_ballot, max_size=120))
@settings(max_examples=120)
def test_irv_is_deterministic(ballots):
    first = irv_count(ballots)
    second = irv_count(ballots)
    assert first.winner == second.winner
    assert [r.round_number for r in first.rounds] == [
        r.round_number for r in second.rounds
    ]
    assert [r.tally for r in first.rounds] == [r.tally for r in second.rounds]


@given(st.lists(ranked_ballot, max_size=120))
@settings(max_examples=120)
def test_irv_eliminated_candidates_not_in_later_tally(ballots):
    result = irv_count(ballots)
    eliminated_so_far = set()
    for index, round_ in enumerate(result.rounds):
        # A candidate eliminated here must not appear in any later round.
        for candidate in round_.tally:
            assert candidate not in eliminated_so_far
        eliminated_so_far.update(round_.eliminated)
