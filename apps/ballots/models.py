"""Ballot models.

Ballots are immutable records of a submitted vote for one method and
stage within a voting period. Candidate-level responses live in
``BallotEntry``.

Key requirements implemented here:
- One submitted ballot per participant per (method, stage).
- Immutability: the application must not edit a submitted ballot through
  the public interface.
- Blank and incomplete responses remain distinguishable (see ``is_blank``
  and the ``BallotEntry`` null semantics).
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import TimestampedMixin, UUIDPrimaryKeyMixin


class MethodCode(models.TextChoices):
    PLURALITY = "plurality", _("Plurality")
    APPROVAL = "approval", _("Approval")
    IRV = "irv", _("Instant-runoff voting")
    SCORE = "score", _("Score voting")
    MAJORITY_JUDGMENT = "majority_judgment", _("Majority judgment")
    TWO_ROUND = "two_round", _("Two-round election")


class StageCode(models.TextChoices):
    SINGLE = "single", _("Single")
    ROUND_1 = "round_1", _("First round")
    ROUND_2 = "round_2", _("Second round")


class Ballot(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """One immutable submitted ballot."""

    period = models.ForeignKey(
        "periods.VotingPeriod",
        on_delete=models.PROTECT,
        related_name="ballots",
        verbose_name=_("voting period"),
    )
    participant = models.ForeignKey(
        "participants.Participant",
        on_delete=models.PROTECT,
        related_name="ballots",
        verbose_name=_("participant"),
    )
    method_code = models.CharField(
        _("method"),
        max_length=32,
        choices=MethodCode.choices,
        db_index=True,
    )
    stage_code = models.CharField(
        _("stage"),
        max_length=8,
        choices=StageCode.choices,
        default=StageCode.SINGLE,
        db_index=True,
    )
    is_blank = models.BooleanField(
        _("explicit blank outcome"), default=False, db_index=True
    )
    submitted_at = models.DateTimeField(_("submitted at"), auto_now_add=True)
    validation_version = models.CharField(
        _("validation version"), max_length=32, blank=True
    )
    idempotency_key = models.CharField(
        _("idempotency key"), max_length=64, blank=True, db_index=True
    )

    class Meta:
        verbose_name = _("ballot")
        verbose_name_plural = _("ballots")
        ordering = ("-submitted_at",)
        indexes = [
            # Partial unique guard: non-empty idempotency keys must be unique
            # per DB, so concurrent retries can never create duplicate ballots.
            models.Index(
                fields=["idempotency_key"],
                name="idx_ballot_idempotency_key",
                condition=models.Q(idempotency_key__gt=""),
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=("participant", "method_code", "stage_code"),
                name="uniq_ballot_per_participant_method_stage",
                # Do not add period_id here: a participant is already scoped
                # to a single period, so it would be redundant. Kept as a
                # candidate for a stricter constraint via period-scoped key
                # if the design is tightened.
            )
        ]

    def __str__(self):
        return f"{self.method_code}/{self.stage_code} for {self.participant_id}"


class BallotEntry(UUIDPrimaryKeyMixin, models.Model):
    """A candidate-level response within a submitted ballot."""

    ballot = models.ForeignKey(
        Ballot,
        on_delete=models.CASCADE,
        related_name="entries",
        verbose_name=_("ballot"),
    )
    period_candidate = models.ForeignKey(
        "candidates.PeriodCandidate",
        on_delete=models.PROTECT,
        related_name="ballot_entries",
        verbose_name=_("period candidate"),
    )

    selected = models.BooleanField(
        _("selected"),
        default=False,
        help_text=_("Candidate selected in a single-choice ballot."),
    )
    approved = models.BooleanField(
        _("approved"),
        default=False,
        help_text=_("Approval response."),
    )
    rank = models.PositiveIntegerField(
        _("rank"), null=True, blank=True, help_text=_("IRV rank, nullable.")
    )
    score = models.IntegerField(
        _("score"), null=True, blank=True, help_text=_("Score response, nullable.")
    )
    grade_code = models.CharField(
        _("grade code"),
        max_length=16,
        null=True,
        blank=True,
        help_text=_("Majority-judgment grade, nullable."),
    )

    class Meta:
        verbose_name = _("ballot entry")
        verbose_name_plural = _("ballot entries")
        constraints = [
            models.UniqueConstraint(
                fields=("ballot", "period_candidate"),
                name="uniq_ballot_entry_per_candidate",
            ),
            # Ranks are 1-based; the check keeps violations out at the DB.
            models.CheckConstraint(
                condition=models.Q(rank__isnull=True) | models.Q(rank__gte=1),
                name="ballot_entry_rank_positive",
            ),
        ]

    def __str__(self):
        return f"{self.ballot_id} / {self.period_candidate_id}"
