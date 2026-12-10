"""Administrative audit events.

Records sensitive administrative operations. Must never contain
passwords, email addresses, ballot contents, session tokens or other
secrets. Protected against ordinary administrator editing.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import UUIDPrimaryKeyMixin


class AdminAuditEvent(UUIDPrimaryKeyMixin, models.Model):
    """A sensitive administrative operation record."""

    class Outcome(models.TextChoices):
        SUCCESS = "success", _("Success")
        FAILURE = "failure", _("Failure")

    admin_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="audit_events",
        verbose_name=_("administrator"),
    )
    action = models.CharField(_("action"), max_length=64, db_index=True)
    object_type = models.CharField(_("object type"), max_length=64, blank=True)
    object_id = models.CharField(_("object ID"), max_length=64, blank=True)
    timestamp = models.DateTimeField(_("timestamp"), auto_now_add=True, db_index=True)
    outcome = models.CharField(
        _("outcome"),
        max_length=16,
        choices=Outcome.choices,
        default=Outcome.SUCCESS,
    )
    before_summary = models.TextField(_("before summary"), blank=True)
    after_summary = models.TextField(_("after summary"), blank=True)
    request_id = models.CharField(_("request ID"), max_length=64, blank=True)

    class Meta:
        verbose_name = _("audit event")
        verbose_name_plural = _("audit events")
        ordering = ("-timestamp",)

    def __str__(self):
        return f"{self.action} / {self.timestamp:%Y-%m-%d %H:%M}"
