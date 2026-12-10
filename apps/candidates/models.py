"""Candidate models.

Two distinct records per the technical specification:

- ``Candidate`` is the canonical, reusable candidate record. It is not
  the historical source of truth for a past period.
- ``PeriodCandidate`` is the immutable snapshot of a candidate for one
  specific voting period. Historical display data must always come from
  this snapshot, never from ``Candidate``.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import TimestampedMixin, UUIDPrimaryKeyMixin


class Candidate(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """Canonical candidate record, reusable across periods."""

    internal_reference = models.CharField(
        _("internal reference"),
        max_length=64,
        unique=True,
        db_index=True,
        help_text=(
            "Stable internal identifier, independent of the candidate's "
            "display name and of any single period."
        ),
    )

    class Meta:
        verbose_name = _("candidate")
        verbose_name_plural = _("candidates")

    def __str__(self):
        return self.internal_reference


class PeriodCandidate(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """Immutable candidate snapshot for a specific voting period."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        INACTIVE = "inactive", _("Inactive")
        WITHDRAWN = "withdrawn", _("Withdrawn")
        PENDING = "pending", _("Pending")

    period = models.ForeignKey(
        "periods.VotingPeriod",
        on_delete=models.PROTECT,
        related_name="candidates",
        verbose_name=_("voting period"),
    )
    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.PROTECT,
        related_name="period_snapshots",
        verbose_name=_("candidate"),
    )
    display_name = models.CharField(
        _("display name"), max_length=200, help_text="Name as displayed in this period."
    )
    surname_sort_key = models.CharField(
        _("surname sort key"),
        max_length=200,
        db_index=True,
        help_text="Stable alphabetical sorting key by surname.",
    )
    biography = models.TextField(
        _("biography"), blank=True, help_text="Approved period-specific biography."
    )
    source_url = models.URLField(
        _("source URL"), blank=True, help_text="Candidate source page."
    )
    image_reference = models.CharField(
        _("image reference"), max_length=255, blank=True, help_text="Optional image."
    )
    status = models.CharField(
        _("status"),
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    display_order = models.PositiveIntegerField(
        _("display order"), null=True, blank=True, help_text="Optional explicit ordering."
    )

    class Meta:
        verbose_name = _("period candidate")
        verbose_name_plural = _("period candidates")
        ordering = ("surname_sort_key", "display_name")
        constraints = [
            models.UniqueConstraint(
                fields=("period", "candidate"), name="uniq_period_candidate"
            )
        ]

    def __str__(self):
        return f"{self.display_name} ({self.period.slug})"
