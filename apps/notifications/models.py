"""Notification requests.

A single optional one-off email notification when results are published.
Stored separately from participants and ballots: no participant ID,
session ID or ballot ID is stored, and the email is encrypted at rest.
Deleted automatically after successful sending or after a documented
failure-retention period.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import TimestampedMixin, UUIDPrimaryKeyMixin


class NotificationRequest(UUIDPrimaryKeyMixin, TimestampedMixin, models.Model):
    """A pending/sent one-off publication notification request."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        SENDING = "sending", _("Sending")
        SENT = "sent", _("Sent")
        FAILED = "failed", _("Failed")

    period = models.ForeignKey(
        "periods.VotingPeriod",
        on_delete=models.PROTECT,
        related_name="notification_requests",
        verbose_name=_("voting period"),
    )

    # Encrypted at application level or via an equivalent managed mechanism.
    email_encrypted = models.BinaryField(_("encrypted email"))

    status = models.CharField(
        _("status"),
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    attempt_count = models.PositiveIntegerField(_("attempt count"), default=0)
    last_attempt_at = models.DateTimeField(_("last attempt at"), null=True, blank=True)
    sent_at = models.DateTimeField(_("sent at"), null=True, blank=True)
    delete_after = models.DateTimeField(_("delete after"), null=True, blank=True)

    class Meta:
        verbose_name = _("notification request")
        verbose_name_plural = _("notification requests")
        ordering = ("-created_at",)

    def __str__(self):
        return f"Notification {self.status} for {self.period.slug}"
