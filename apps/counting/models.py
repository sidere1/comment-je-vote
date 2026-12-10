"""Method configuration model.

Holds one JSONB configuration per method and voting period, plus the
algorithm version that produced results. This is the Django-side record;
the actual counting logic lives in the pure ``counting`` package and must
never import Django models or query the database.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.ballots.models import MethodCode
from apps.common.models import TimestampedMixin, UUIDPrimaryKeyMixin


class MethodConfiguration(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """Configuration for one method within one voting period."""

    period = models.ForeignKey(
        "periods.VotingPeriod",
        on_delete=models.PROTECT,
        related_name="method_configurations",
        verbose_name=_("voting period"),
    )
    method_code = models.CharField(
        _("method code"),
        max_length=32,
        choices=MethodCode.choices,
        db_index=True,
    )
    enabled = models.BooleanField(_("enabled"), default=True)
    opens_at = models.DateTimeField(_("opens at"), null=True, blank=True)
    closes_at = models.DateTimeField(_("closes at"), null=True, blank=True)

    # Validated method-specific settings, e.g. score min/max, MJ grade
    # order, tie-handling and availability.
    configuration = models.JSONField(_("configuration"), default=dict, blank=True)
    algorithm_version = models.CharField(
        _("algorithm version"), max_length=32, blank=True
    )

    class Meta:
        verbose_name = _("method configuration")
        verbose_name_plural = _("method configurations")
        constraints = [
            models.UniqueConstraint(
                fields=("period", "method_code"), name="uniq_method_config_per_period"
            )
        ]

    def __str__(self):
        return f"{self.method_code} for {self.period.slug}"
