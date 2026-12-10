"""Public "notify me when results are published" form."""

from django import forms
from django.utils.translation import gettext_lazy as _


class NotifyMeForm(forms.Form):
    """A single optional email address; results are announced by e-mail.

    The address is stored encrypted (see ``apps.notifications.crypto``),
    unlinked from any participant, ballot or session.
    """

    email = forms.EmailField(
        label=_("Adresse e-mail"),
        max_length=254,
        widget=forms.EmailInput(attrs={"placeholder": _("votre@adresse.fr")}),
        error_messages={
            "invalid": _("Merci de saisir une adresse e-mail valide."),
        },
    )
