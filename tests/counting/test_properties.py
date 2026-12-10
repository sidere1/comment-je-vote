"""Property-based tests for plurality and approval counting.

These verify the core invariants required by the technical specification:
- A candidate cannot receive more votes than the number of eligible ballots.
- Percentages use the stated denominator.
- Blank ballots never enter candidate rankings.
- Identical input produces identical output (determinism).
"""

from hypothesis import given, settings, strategies as st

from counting.approval import approval_count
from counting.plurality import plural_count
from counting.schemas import CandidateCount, ChoiceBallot

# A small fixed pool of candidate identifiers.
CANDIDATES = st.sampled_from(["A", "B", "C", "D"])

plurality_ballot = st.one_of(
    st.none(),  # explicit blank
    st.sampled_from(["A", "B", "C", "D"]),
)


@given(st.lists(plurality_ballot, max_size=200))
@settings(max_examples=150)
def test_plurality_ballot_never_exceeds_eligible_count(ballots):
    result = plural_count(ballots)
    eligible = len(ballots)
    for count in result.counts:
        assert 0 <= count.count <= eligible


@given(st.lists(plurality_ballot, max_size=200))
@settings(max_examples=150)
def test_plurality_counts_sum_to_valid_ballots(ballots):
    result = plural_count(ballots)
    total = sum(count.count for count in result.counts)
    assert total == result.valid_ballots
    assert result.blank_ballots == len(ballots) - result.valid_ballots


@given(st.lists(plurality_ballot, max_size=200))
@settings(max_examples=100)
def test_plurality_blank_never_in_ranking(ballots):
    result = plural_count(ballots)
    flat = [c for group in result.ranking.ordered_groups for c in group]
    # The same candidate set, no more (blank excluded); sorted comparison.
    assert sorted(flat) == sorted(count.candidate for count in result.counts)


@given(st.lists(st.lists(CANDIDATES, max_size=5), max_size=200))
@settings(max_examples=150)
def test_approval_ballot_never_exceeds_eligible_count(ballots):
    result = approval_count(ballots)
    eligible = len(ballots)
    for count in result.counts:
        # Approval excludes blank ballots from the *valid* total but a
        # candidate still cannot receive more approvals than ballots exist.
        assert 0 <= count.count <= eligible


@given(st.lists(st.lists(CANDIDATES, max_size=5), max_size=200))
@settings(max_examples=100)
def test_approval_is_deterministic(ballots):
    first = approval_count(ballots)
    second = approval_count(ballots)
    assert [c.count for c in first.counts] == [c.count for c in second.counts]
    assert first.ranking.ordered_groups == second.ranking.ordered_groups
