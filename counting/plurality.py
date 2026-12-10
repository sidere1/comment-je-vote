"""Plurality (first-past-the-post) counting.

A valid plurality ballot selects exactly one candidate, or the explicit
blank option. Each ballot gives one vote to its selected candidate; the
candidate with the most votes wins and need not have majority support.

Blank ballots never enter the candidate ranking or the valid denominator.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from .common import build_ranking, percentage, total_votes
from .schemas import CandidateCount, ChoiceBallot, CandidateID, Ranking


@dataclass(frozen=True)
class PluralityResult:
    """Result of a plurality count."""

    counts: List[CandidateCount]
    ranking: Ranking
    valid_ballots: int
    blank_ballots: int
    total_ballots: int
    winner: Optional[CandidateID]
    # Whether the leading candidate holds more than half of the *valid*
    # (non-blank) ballots. ``None`` when there is no valid ballot.
    has_absolute_majority: Optional[bool]

    @property
    def denominator(self) -> int:
        """The stated percentage denominator: valid non-blank ballots."""
        return self.valid_ballots


def plural_count(ballots: Sequence[ChoiceBallot]) -> PluralityResult:
    """Count a plurality election.

    Each element of ``ballots`` is either ``None`` (explicit blank) or the
    selected ``CandidateID``. A non-None selection is counted as one vote.
    """
    total_ballots = len(ballots)
    tally = Counter()
    blank_ballots = 0
    for ballot in ballots:
        if ballot is None:
            blank_ballots += 1
        else:
            tally[ballot] += 1

    valid_ballots = total_ballots - blank_ballots

    counts: List[CandidateCount] = []
    for candidate, votes in tally.items():
        counts.append(
            CandidateCount(
                candidate=candidate,
                count=votes,
                percentage=percentage(votes, valid_ballots),
            )
        )

    ranking = build_ranking(counts)
    winner = ranking.ordered_groups[0][0] if ranking.ordered_groups else None

    has_absolute_majority = None
    if valid_ballots and winner is not None:
        winner_votes = next(c.count for c in counts if c.candidate == winner)
        # Strict majority of valid ballots.
        has_absolute_majority = winner_votes * 2 > valid_ballots

    return PluralityResult(
        counts=counts,
        ranking=ranking,
        valid_ballots=valid_ballots,
        blank_ballots=blank_ballots,
        total_ballots=total_ballots,
        winner=winner,
        has_absolute_majority=has_absolute_majority,
    )
