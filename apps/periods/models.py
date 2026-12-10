"""Voting-period model.

Each ``VotingPeriod`` is one independently configured voting event with
its own candidate-list version, enabled methods, thresholds and results.
Historical results must remain tied to the period in which they were
produced.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import TimestampedMixin, UUIDPrimaryKeyMixin


class VotingPeriod(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """One independently configured voting period."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SCHEDULED = "scheduled", _("Scheduled")
        OPEN = "open", _("Open")
        CLOSED = "closed", _("Closed")
        ARCHIVED = "archived", _("Archived")

    slug = models.SlugField(_("slug"), max_length=100, unique=True, db_index=True)
    title = models.CharField(_("title"), max_length=255)

    status = models.CharField(
        _("status"),
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )

    starts_at = models.DateTimeField(_("starts at"), null=True, blank=True)
    ends_at = models.DateTimeField(_("ends at"), null=True, blank=True)

    # Minimum valid first-round ballots required before the second round
    # can be opened. Independent from the alternative publication threshold.
    first_round_threshold = models.PositiveIntegerField(
        _("first round threshold"),
        default=1,
        help_text=_(
            "Minimum valid first-round ballots required before the second "
            "round can be opened."
        ),
    )

    # Global publication threshold for alternative-method results. It is
    # the minimum number of distinct participants with a valid ballot
    # across the enabled alternative methods.
    alternative_publication_threshold = models.PositiveIntegerField(
        _("alternative publication threshold"),
        default=1,
        help_text=_(
            "Global publication threshold for alternative-method results "
            "based on the minimum per-method participant count."
        ),
    )

    published_at = models.DateTimeField(_("published at"), null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_voting_periods",
        verbose_name=_("created by"),
    )

    class Meta:
        verbose_name = _("voting period")
        verbose_name_plural = _("voting periods")
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.title} ({self.slug})"

    def is_accepting_new_ballots(self) -> bool:
        """Draft periods accept no ballots; closed/archived accept none."""
        return self.status in (self.Status.SCHEDULED, self.Status.OPEN)
