"""Tests for the method-specific ballot forms (``apps.ballots.forms``)."""

import pytest

from apps.ballots.forms import (
    ApprovalBallotForm,
    IRVBallotForm,
    MajorityJudgmentBallotForm,
    PluralityBallotForm,
    ScoreBallotForm,
)

SCORE_CONFIG = {"scale_min": 0, "scale_max": 5}
MJ_CONFIG = {"grade_levels": ["reject", "poor", "fair", "good", "excellent"]}


class _C:
    """Stand-in PeriodCandidate exposing the attributes the forms read."""

    def __init__(self, cid, name):
        self.id = cid
        self.display_name = name


CANDIDATES = [_C("a", "Alpha"), _C("b", "Bravo")]


def test_plurality_payload():
    form = PluralityBallotForm(data={"choices": "a"}, candidates=CANDIDATES)
    assert form.is_valid()
    assert form.to_payload() == {"selected": "a"}
    blank = PluralityBallotForm(data={"choices": "__blank__"}, candidates=CANDIDATES)
    assert blank.is_valid()
    assert blank.to_payload() == {"selected": None, "blank": True}


def test_approval_payload_multiple_and_zero():
    form = ApprovalBallotForm(
        data={"approved": ["a", "b"]}, candidates=CANDIDATES
    )
    assert form.is_valid()
    assert set(form.to_payload()["approved"]) == {"a", "b"}
    empty = ApprovalBallotForm(data={}, candidates=CANDIDATES)
    assert empty.is_valid()
    assert empty.to_payload() == {"approved": []}


def test_irv_payload_partial_and_blank():
    form = IRVBallotForm(
        data={"rank_a": "1", "rank_b": "2"}, candidates=CANDIDATES
    )
    assert form.is_valid()
    assert form.to_payload() == {"rankings": {"a": 1, "b": 2}}

    partial = IRVBallotForm(
        data={"rank_a": "2"}, candidates=CANDIDATES
    )
    assert partial.is_valid()
    assert partial.to_payload() == {"rankings": {"a": 2}}

    blank = IRVBallotForm(data={"blank": "on"}, candidates=CANDIDATES)
    assert blank.is_valid()
    assert blank.to_payload() == {"rankings": {}, "blank": True}


def test_irv_duplicate_rank_is_invalid():
    form = IRVBallotForm(
        data={"rank_a": "1", "rank_b": "1"}, candidates=CANDIDATES
    )
    assert form.is_valid() is False


def test_score_payload_and_scale():
    form = ScoreBallotForm(
        data={"score_a": "5"}, candidates=CANDIDATES, config=SCORE_CONFIG
    )
    assert form.is_valid()
    assert form.to_payload() == {"scores": {"a": 5}}
    # Un-scored candidate is simply absent.
    assert "b" not in form.to_payload()["scores"]

    out_of_range = ScoreBallotForm(
        data={"score_a": "99"}, candidates=CANDIDATES, config=SCORE_CONFIG
    )
    assert out_of_range.is_valid() is False


def test_majority_judgment_payload():
    form = MajorityJudgmentBallotForm(
        data={"grade_a": "good"}, candidates=CANDIDATES, config=MJ_CONFIG
    )
    assert form.is_valid()
    assert form.to_payload() == {"grades": {"a": "good"}}

    blank = MajorityJudgmentBallotForm(
        data={"blank": "on"}, candidates=CANDIDATES, config=MJ_CONFIG
    )
    assert blank.is_valid()
    assert blank.to_payload() == {"grades": {}, "blank": True}
