"""Approval voting counting.

An approval ballot approves any number of candidates (including zero).
Each approved candidate receives one point; the candidate with the most
points wins.

Zero approvals submitted as an explicit blank outcome is a distinct,
separate result and never enters candidate rankings.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import List, Optional, Sequence

from .common import build_ranking, percentage
from .schemas import ApprovalBallot, CandidateCount, CandidateID, Ranking


@dataclass(frozen=True)
class ApprovalResult:
    """Result of an approval count."""

    counts: List[CandidateCount]
    ranking: Ranking
    valid_ballots: int
    blank_ballots: int
    total_ballots: int
    winner: Optional[CandidateID]
    # Percentage denominator: valid (non-blank) approval ballots. Because a
    # ballot may approve many candidates, percentages do not sum to 100%.
    denominator: int


def approval_count(ballots: Sequence[ApprovalBallot]) -> ApprovalResult:
    """Count an approval election.

    Each element of ``ballots`` is a non-empty collection of approved
    ``CandidateID`` values. An empty ballot is an explicit blank outcome.
    """
    total_ballots = len(ballots)
    tally = Counter()
    blank_ballots = 0
    for approved in ballots:
        # Normalise to a set to avoid double-counting a repeated id.
        uniq = set(approved)
        if not uniq:
            blank_ballots += 1
            continue
        for candidate in uniq:
            tally[candidate] += 1

    valid_ballots = total_ballots - blank_ballots
    # A ballot may approve many candidates, so denominator != sum of counts.
    counts: List[CandidateCount] = [
        CandidateCount(
            candidate=candidate,
            count=votes,
            percentage=percentage(votes, valid_ballots),
        )
        for candidate, votes in tally.items()
    ]

    ranking = build_ranking(counts)
    winner = ranking.ordered_groups[0][0] if ranking.ordered_groups else None

    return ApprovalResult(
        counts=counts,
        ranking=ranking,
        valid_ballots=valid_ballots,
        blank_ballots=blank_ballots,
        total_ballots=total_ballots,
        winner=winner,
        denominator=valid_ballots,
    )
