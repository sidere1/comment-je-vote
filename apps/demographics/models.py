"""Optional demographic responses.

Deliberately UNLINKED: no participant ID, ballot ID, email or session key
is stored here. There must be no join path from a demographic response to
a ballot or participant.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.common.models import UUIDPrimaryKeyMixin


class DemographicResponse(UUIDPrimaryKeyMixin, models.Model):
    """One anonymous, optional demographic response."""

    class Gender(models.TextChoices):
        WOMAN = "woman", _("Femme")
        MAN = "man", _("Homme")
        NON_BINARY = "non_binary", _("Non binaire")
        PREFER_NOT_TO_SAY = "prefer_not_to_say", _("Je ne souhaite pas répondre")

    age_group = models.CharField(
        _("age group"), max_length=32, blank=True, help_text=_("Optional age range.")
    )
    region_code = models.CharField(
        _("region code"),
        max_length=16,
        blank=True,
        help_text=_("Optional French administrative region."),
    )
    gender = models.CharField(
        _("gender"),
        max_length=24,
        choices=Gender.choices,
        blank=True,
        help_text=_("Optional gender, with a 'prefer not to say' option."),
    )
    submitted_at = models.DateTimeField(_("submitted at"), auto_now_add=True)

    class Meta:
        verbose_name = _("demographic response")
        verbose_name_plural = _("demographic responses")
        ordering = ("-submitted_at",)

    def __str__(self):
        return str(self.pk)
