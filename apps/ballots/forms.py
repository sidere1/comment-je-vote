"""Ballot submission forms (public site)."""

from __future__ import annotations

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.ballots.validation import BallotValidationError

# Sentinal choice value for an explicit blank plurality vote.
BLANK_CHOICE_VALUE = "__blank__"


class PluralityBallotForm(forms.Form):
    """A single-choice plurality ballot.

    ``candidates`` is an ordered sequence of ``PeriodCandidate`` for the
    period; the explicit blank option is appended automatically.
    """

    choices = forms.ChoiceField(
        widget=forms.RadioSelect,
        label=_("Votre choix"),
        error_messages={"required": _("Sélectionnez un candidat ou le vote blanc.")},
    )

    def __init__(self, *args, candidates=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._candidates = list(candidates or [])
        choices = [(str(c.id), c.display_name) for c in self._candidates]
        choices.append((BLANK_CHOICE_VALUE, _("Vote blanc")))
        self.fields["choices"].choices = choices

    def to_payload(self) -> dict:
        """Convert the cleaned choice into the submission-service payload."""
        value = self.cleaned_data["choices"]
        if value == BLANK_CHOICE_VALUE:
            return {"selected": None, "blank": True}
        return {"selected": value}

    def payload_error(self, exc: BallotValidationError) -> None:
        """Expose a service-side ``BallotValidationError`` as a form error."""
        self.add_error("choices", exc.message)
