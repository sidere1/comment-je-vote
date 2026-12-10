"""Calculation-run model.

Captures a reproducible snapshot of a counting result, including the
exact algorithm version, configuration hash and input hash so that
historical results can be reproduced and the currently published result
is unambiguous.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.ballots.models import MethodCode
from apps.common.models import TimestampedMixin, UUIDPrimaryKeyMixin


class CalculationRun(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """A reproducible result snapshot for one method in one period."""

    period = models.ForeignKey(
        "periods.VotingPeriod",
        on_delete=models.PROTECT,
        related_name="calculation_runs",
        verbose_name=_("voting period"),
    )
    method_code = models.CharField(
        _("method code"),
        max_length=32,
        choices=MethodCode.choices,
        db_index=True,
    )
    algorithm_version = models.CharField(_("algorithm version"), max_length=32)
    configuration_hash = models.CharField(_("configuration hash"), max_length=64)
    input_hash = models.CharField(_("input hash"), max_length=64)

    input_cutoff_at = models.DateTimeField(_("input cutoff at"))

    # Structured, schema-validated JSONB result.
    result_payload = models.JSONField(_("result payload"), default=dict)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="calculation_runs",
        verbose_name=_("created by"),
    )
    is_published = models.BooleanField(
        _("published"), default=False, db_index=True, help_text=(
            "Marks the currently published calculation run for this method."
        )
    )
    published_at = models.DateTimeField(_("published at"), null=True, blank=True)

    class Meta:
        verbose_name = _("calculation run")
        verbose_name_plural = _("calculation runs")
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.method_code} run for {self.period.slug} ({self.created_at:%Y-%m-%d})"
