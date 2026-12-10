"""Two-round presidential election counting.

The conventional two-round system is a separate part of the experiment
and always appears before the alternative methods. Rules (per the
functional reference and technical specification §4.7):

- **First round:** each participant selects exactly one candidate. Unlike
  the alternative methods there is *no blank option* here; a ballot that
  involves no choice is simply a non-participating (absent) ballot.
- If a candidate receives an absolute majority (> half of valid
  first-round ballots) they win outright and there is no second round.
- Otherwise the two highest-scoring candidates qualify.
- **Second round:** voters choose between the two qualifiers. The higher
  total wins; a second-round tie does not invent a winner.
- **Qualification ties:** when the tie for a qualification position cannot
  be resolved automatically (a candidate outside the qualifiers has the
  same count as the last qualifier), the engine does NOT guess. It blocks
  automatic qualification and reports the deadlock for the documented
  administrative resolution rule.
- Participation changes (first-round vs second-round totals) are reported.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .common import build_ranking, percentage, total_votes
from .schemas import CandidateCount, CandidateID, Ranking


@dataclass(frozen=True)
class TwoRoundResult:
    """Result of a two-round count.

    ``winner`` is the overall winner: the first-round absolute-majority
    winner if the election ended in round one, otherwise the second-round
    winner. It is ``None`` when the outcome is blocked or tied.
    """

    first_candidates: List[CandidateCount]
    first_total: int
    first_ranking: Ranking
    # Absolute-majority winner of the first round, if any.
    first_round_winner: Optional[CandidateID] = None
    # The two candidates that qualified (or None when blocked / ended).
    second_round_candidates: Tuple[CandidateID, ...] = ()
    # True when a first-round qualification tie blocks automatic progress.
    qualification_blocked: bool = False
    # Second-round tallies, or None when no second round was counted.
    second_candidates: Optional[List[CandidateCount]] = None
    second_total: Optional[int] = None
    second_round_tie: bool = False
    # Winner of the second round (not set when blocked, tied, or absent).
    second_round_winner: Optional[CandidateID] = None

    @property
    def winner(self) -> Optional[CandidateID]:
        """Overall winner: the first-round absolute-majority winner or the
        second-round winner; None when blocked or tied."""
        if self.first_round_winner is not None:
            return self.first_round_winner
        if self.second_round_winner is not None:
            return self.second_round_winner
        return None

    @property
    def participation_change(self) -> Optional[int]:
        """Second-round total minus first-round total, when comparable."""
        if self.second_total is None:
            return None
        return self.second_total - self.first_total


def _qualify(
    counts: List[CandidateCount], places: int
) -> Tuple[Tuple[CandidateID, ...], bool]:
    """Select the top ``places`` candidates, or report an ambiguous tie.

    Returns ``(qualifiers, blocked)``. ``blocked`` is True when candidates
    are tied at a qualification boundary so that the qualifiers cannot be
    determined without a resolution rule.
    """
    ranked_groups = [
        tuple(sorted(group)) for group in _groups_by_count(counts)
    ]
    qualified: List[CandidateID] = []
    for group in ranked_groups:
        if len(qualified) == places:
            break
        need = places - len(qualified)
        if len(group) <= need:
            qualified.extend(group)
        else:
            # This group of exactly-tied candidates straddles the cutoff:
            # we lack a rule to pick among equals, so qualification is
            # blocked rather than guessed.
            return tuple(qualified), True
    return tuple(qualified), False


def _groups_by_count(
    counts: List[CandidateCount],
) -> List[Tuple[CandidateID, ...]]:
    """Group candidates by equal count, descending."""
    by_count: Dict[int, List[CandidateID]] = {}
    for c in counts:
        by_count.setdefault(c.count, []).append(c.candidate)
    return [tuple(by_count[count]) for count in sorted(by_count, reverse=True)]


def two_round_count(
    first_round_ballots: Sequence[CandidateID],
    second_round_ballots: Optional[Sequence[CandidateID]] = None,
    *,
    candidates: Optional[Sequence[CandidateID]] = None,
    qualifying_places: int = 2,
) -> TwoRoundResult:
    """Count a two-round election.

    ``first_round_ballots`` is one candidate ID per first-round voter (no
    blank option). ``second_round_ballots``, when provided and there are
    exactly ``qualifying_places`` qualifiers, contains one candidate ID per
    second-round voter, restricted to the qualifiers.

    ``candidates`` optionally supplies the full candidate universe so that
    candidates receiving zero first-round votes still appear explicitly.
    """
    tally = Counter(first_round_ballots)
    first_total = len(first_round_ballots)

    # Optional explicit universe.
    universe = list(candidates) if candidates is not None else list(tally)
    counts: List[CandidateCount] = []
    for candidate in universe:
        votes = tally.get(candidate, 0)
        counts.append(
            CandidateCount(
                candidate=candidate,
                count=votes,
                percentage=percentage(votes, first_total),
            )
        )
    ranking = build_ranking(counts)

    # Absolute majority in the first round -> elected outright.
    first_round_winner: Optional[CandidateID] = None
    if first_total and ranking.ordered_groups:
        leader = ranking.ordered_groups[0][0]
        leader_votes = next(c.count for c in counts if c.candidate == leader)
        if leader_votes * 2 > first_total:
            first_round_winner = leader
            return TwoRoundResult(
                first_candidates=counts,
                first_total=first_total,
                first_ranking=ranking,
                first_round_winner=first_round_winner,
                second_round_candidates=(),
            )

    # Qualification of the top `places` candidates.
    qualifiers, blocked = _qualify(counts, qualifying_places)

    if blocked or len(qualifiers) != qualifying_places:
        return TwoRoundResult(
            first_candidates=counts,
            first_total=first_total,
            first_ranking=ranking,
            first_round_winner=None,
            second_round_candidates=tuple(qualifiers),
            qualification_blocked=blocked,
        )

    qualifiers_tuple = tuple(qualifiers)

    # No second-round data supplied -> report qualification only.
    if second_round_ballots is None:
        return TwoRoundResult(
            first_candidates=counts,
            first_total=first_total,
            first_ranking=ranking,
            first_round_winner=None,
            second_round_candidates=qualifiers_tuple,
        )

    second_tally = Counter(second_round_ballots)
    second_total = len(second_round_ballots)
    second_counts: List[CandidateCount] = []
    for candidate in qualifiers_tuple:
        votes = second_tally.get(candidate, 0)
        second_counts.append(
            CandidateCount(
                candidate=candidate,
                count=votes,
                percentage=percentage(votes, second_total),
            )
        )
    second_ranking = build_ranking(second_counts)

    second_winner: Optional[CandidateID] = None
    second_tie = False
    if second_ranking.ordered_groups:
        top_group = second_ranking.ordered_groups[0]
        # A multi-member top group means the two qualifiers are exactly tied.
        second_tie = len(top_group) > 1
        if not second_tie:
            second_winner = top_group[0]

    return TwoRoundResult(
        first_candidates=counts,
        first_total=first_total,
        first_ranking=ranking,
        first_round_winner=None,
        second_round_candidates=qualifiers_tuple,
        second_candidates=second_counts,
        second_total=second_total,
        second_round_tie=second_tie,
        second_round_winner=second_winner,
    )


def _votes_for(candidate: CandidateID, counts: List[CandidateCount]) -> int:
    for c in counts:
        if c.candidate == candidate:
            return c.count
    return 0
