"""Pseudonymous participant model.

A participant is scoped to one voting period and identified only by a
cryptographically random UUID. No IP address, full user-agent, name or
email may ever be stored here.
"""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.common.models import UUIDPrimaryKeyMixin

DEFAULT_SESSION_TTL = 30 * 24 * 60 * 60  # seconds, matching the session cookie age


class Participant(UUIDPrimaryKeyMixin, models.Model):
    """A pseudonymous participant scoped to one voting period."""

    period = models.ForeignKey(
        "periods.VotingPeriod",
        on_delete=models.PROTECT,
        related_name="participants",
        verbose_name=_("voting period"),
    )
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    last_activity_at = models.DateTimeField(_("last activity at"), default=timezone.now)
    session_expires_at = models.DateTimeField(_("session expires at"))

    class Meta:
        verbose_name = _("participant")
        verbose_name_plural = _("participants")
        ordering = ("-created_at",)

    def __str__(self):
        return str(self.pk)

    def is_session_valid(self, now=None) -> bool:
        now = now or timezone.now()
        return self.session_expires_at > now

    def touch(self) -> None:
        self.last_activity_at = timezone.now()
        self.session_expires_at = timezone.now() + timezone.timedelta(
            seconds=DEFAULT_SESSION_TTL
        )
        self.save(update_fields=["last_activity_at", "session_expires_at"])
