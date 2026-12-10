"""Result publication policy.

Decides which method results may be surfaced for a period, applying the
period's publication thresholds (tech spec):

- **two_round** results are shown only once the number of valid first-round
  ballots reaches ``period.first_round_threshold``;
- **alternative methods** (plurality, approval, irv, score and majority
  judgment) are shown only once that method's valid ballots reach
  ``period.alternative_publication_threshold``.

A valid ballot is a non-blank ``Ballot``. Because the service enforces at
most one ballot per (participant, method, stage), counting valid ballots is
equivalent to counting the distinct participants who submitted a usable
response for that method.

The policy is pure decision logic over counts; it never mutates state.
"""

from __future__ import annotations

from typing import List

from apps.ballots.models import Ballot, StageCode

PLURALITY = "plurality"
APPROVAL = "approval"
IRV = "irv"
SCORE = "score"
MAJORITY_JUDGMENT = "majority_judgment"
TWO_ROUND = "two_round"

# The five one-round "alternative" methods gated by the alternative
# publication threshold.
ALTERNATIVE_METHODS = (PLURALITY, APPROVAL, IRV, SCORE, MAJORITY_JUDGMENT)


def valid_ballot_count(period, method_code: str, stage_code=None) -> int:
    """Count non-blank ballots for a method (optionally one stage)."""
    qs = Ballot.objects.filter(
        period=period, method_code=method_code, is_blank=False
    )
    if stage_code is not None:
        qs = qs.filter(stage_code=stage_code)
    return qs.count()


def method_is_ready_for_publication(period, method_code: str) -> bool:
    """Whether the method's result meets its publication threshold."""
    if method_code == TWO_ROUND:
        first = valid_ballot_count(period, TWO_ROUND, StageCode.ROUND_1)
        return first >= period.first_round_threshold
    return (
        valid_ballot_count(period, method_code)
        >= period.alternative_publication_threshold
    )


def enabled_method_codes(period) -> List[str]:
    """Ordered method codes for the period, honouring explicit disables.

    Unconfigured methods are enabled by default (matching
    ``MethodConfiguration.get_or_create``). Only a configuration explicitly
    flagged ``enabled=False`` opts a method out.
    """
    from apps.counting.models import MethodConfiguration

    disabled = set(
        MethodConfiguration.objects.filter(period=period, enabled=False)
        .values_list("method_code", flat=True)
    )
    from apps.ballots.models import MethodCode

    return [code for code in MethodCode.values if code not in disabled]
