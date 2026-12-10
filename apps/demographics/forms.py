"""Public optional demographics questionnaire.

Deliberately anonymous and UNLINKED: the form collects only broad,
non-identifying attributes. No participant, ballot, email or session id is
accepted or stored, so there is no join path from a response back to a
ballot or participant.
"""

from django import forms
from django.utils.translation import gettext_lazy as _

AGE_GROUPS = [
    ("under_18", _("Moins de 18 ans")),
    ("18_24", _("18 - 24 ans")),
    ("25_34", _("25 - 34 ans")),
    ("35_44", _("35 - 44 ans")),
    ("45_54", _("45 - 54 ans")),
    ("55_64", _("55 - 64 ans")),
    ("65_plus", _("65 ans et plus")),
]

REGIONS = [
    ("auvergne-rhone-alpes", _("Auvergne-Rhône-Alpes")),
    ("bourgogne-franche-comte", _("Bourgogne-Franche-Comté")),
    ("bretagne", _("Bretagne")),
    ("centre-val-de-loire", _("Centre-Val de Loire")),
    ("corse", _("Corse")),
    ("grand-est", _("Grand Est")),
    ("hauts-de-france", _("Hauts-de-France")),
    ("ile-de-france", _("Île-de-France")),
    ("normandie", _("Normandie")),
    ("nouvelle-aquitaine", _("Nouvelle-Aquitaine")),
    ("occitanie", _("Occitanie")),
    ("pays-de-la-loire", _("Pays de la Loire")),
    ("provence-alpes-cote-d-azur", _("Provence-Alpes-Côte d'Azur")),
    ("outre-mer", _("Outre-mer / hors de France")),
]

PREFER_NOT_TO_SAY = "prefer_not_to_say"


class DemographicsForm(forms.Form):
    """Optional, anonymous demographic questions (all fields optional)."""

    age_group = forms.ChoiceField(
        label=_("Tranche d'âge"),
        required=False,
        choices=[("", _("Je ne souhaite pas répondre"))] + AGE_GROUPS,
        widget=forms.Select,
    )
    region_code = forms.ChoiceField(
        label=_("Région"),
        required=False,
        choices=[("", _("Je ne souhaite pas répondre"))] + REGIONS,
        widget=forms.Select,
    )
    gender = forms.ChoiceField(
        label=_("Genre"),
        required=False,
        choices=[
            ("", _("Je ne souhaite pas répondre")),
            ("woman", _("Femme")),
            ("man", _("Homme")),
            ("non_binary", _("Non binaire")),
        ],
        widget=forms.Select,
    )

    def demographics_payload(self) -> dict:
        return {
            "age_group": self.cleaned_data.get("age_group") or "",
            "region_code": self.cleaned_data.get("region_code") or "",
            "gender": self.cleaned_data.get("gender") or "",
        }
