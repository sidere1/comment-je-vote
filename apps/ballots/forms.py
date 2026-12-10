"""Ballot submission forms (public site).

Each first-class single-stage ballot method has a form whose ``to_payload()``
returns the DTO the ballot submission service understands. Django-level
validation keeps the UI snappy; ``apps.ballots.validation.validate`` remains
the authoritative check at submission time.
"""

from __future__ import annotations

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.ballots.abuse import HONEYPOT_FIELD
from apps.ballots.validation import BallotValidationError

# Sentinel choice value for an explicit blank plurality vote.
BLANK_CHOICE_VALUE = "__blank__"


class _CandidateBallotFormMixin:
    """Shared helpers for forms built over a period's candidate list."""

    def __init__(self, *args, candidates=None, method_code=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._candidates = list(candidates or [])
        self.method_code = method_code
        self._add_honeypot()

    def _add_honeypot(self):
        """Hidden honeypot field: a bot filling it is silently dropped."""
        self.fields[HONEYPOT_FIELD] = forms.CharField(
            widget=forms.HiddenInput,
            required=False,
            label="",
        )

    def id_choices(self):
        return [(str(c.id), c.display_name) for c in self._candidates]

    def payload_error(self, exc: BallotValidationError) -> None:
        """Expose a service-side ``BallotValidationError`` as a form error."""
        self.add_error(None, exc.message)


class PluralityBallotForm(forms.Form):
    """A single-choice plurality ballot (explicit blank option appended)."""

    choices = forms.ChoiceField(
        widget=forms.RadioSelect(attrs={"class": "choice-list option-grid"}),
        label=_("Votre choix"),
        error_messages={"required": _("Sélectionnez un candidat ou le vote blanc.")},
    )

    def __init__(self, *args, candidates=None, method_code=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._candidates = list(candidates or [])
        self.method_code = method_code
        self.fields[HONEYPOT_FIELD] = forms.CharField(
            widget=forms.HiddenInput, required=False, label="",
        )
        choices = [(str(c.id), c.display_name) for c in self._candidates]
        choices.append((BLANK_CHOICE_VALUE, _("Vote blanc")))
        self.fields["choices"].choices = choices

    def to_payload(self) -> dict:
        value = self.cleaned_data["choices"]
        if value == BLANK_CHOICE_VALUE:
            return {"selected": None, "blank": True}
        return {"selected": value}

    def payload_error(self, exc: BallotValidationError) -> None:
        self.add_error("choices", exc.message)


class TwoRoundBallotForm(_CandidateBallotFormMixin, forms.Form):
    """A single-choice two-round ballot.

    Unlike plurality there is **no blank option** (functional reference);
    a participant either picks exactly one candidate or does not
    participate in that round.
    """

    choices = forms.ChoiceField(
        widget=forms.RadioSelect(attrs={"class": "choice-list option-grid"}),
        label=_("Votre choix"),
        error_messages={"required": _("Sélectionnez un candidat.")},
    )

    def __init__(self, *args, candidates=None, method_code=None, **kwargs):
        super().__init__(
            *args, candidates=candidates, method_code=method_code, **kwargs
        )
        self.fields["choices"].choices = [
            (str(c.id), c.display_name) for c in self._candidates
        ]

    def to_payload(self) -> dict:
        return {"selected": self.cleaned_data["choices"]}

    def payload_error(self, exc: BallotValidationError) -> None:
        self.add_error("choices", exc.message)


class ApprovalBallotForm(_CandidateBallotFormMixin, forms.Form):
    """Approve any number of candidates; none approved is an explicit blank."""

    def __init__(self, *args, candidates=None, method_code=None, **kwargs):
        super().__init__(
            *args, candidates=candidates, method_code=method_code, **kwargs
        )
        self.fields["approved"] = forms.MultipleChoiceField(
            widget=forms.CheckboxSelectMultiple(
                attrs={"class": "choice-list choice-grid"}
            ),
            choices=self.id_choices(),
            required=False,
            label=_("Candidats que vous approuvez"),
            error_messages={},
        )

    def to_payload(self) -> dict:
        # Zero approvals is recorded as an explicit blank outcome.
        return {"approved": list(self.cleaned_data["approved"])}


class IRVBallotForm(_CandidateBallotFormMixin, forms.Form):
    """Rank candidates; rank 1 is best. Partial rankings are allowed."""

    blank = forms.BooleanField(
        required=False,
        label=_("Vote blanc"),
        widget=forms.CheckboxInput(attrs={"class": "blank-check"}),
    )

    def __init__(self, *args, candidates=None, method_code=None, **kwargs):
        super().__init__(
            *args, candidates=candidates, method_code=method_code, **kwargs
        )
        for c in self._candidates:
            self.fields[f"rank_{c.id}"] = forms.IntegerField(
                required=False,
                min_value=1,
                label=c.display_name,
                widget=forms.NumberInput(
                    attrs={
                        "min": 1,
                        "placeholder": _("Rang"),
                        "class": "num-input",
                    }
                ),
                help_text=_("1 = votre premier choix"),
            )

    def clean(self):
        cleaned = super().clean()
        ranking_values = [
            cleaned.get(f"rank_{c.id}")
            for c in self._candidates
            if cleaned.get(f"rank_{c.id}") is not None
        ]
        if not cleaned.get("blank") and len(set(ranking_values)) != len(ranking_values):
            self.add_error(
                None, _("Chaque rang ne doit être utilisé qu'une seule fois.")
            )
        return cleaned

    def to_payload(self) -> dict:
        if self.cleaned_data["blank"]:
            return {"rankings": {}, "blank": True}
        rankings = {
            str(c.id): int(self.cleaned_data[f"rank_{c.id}"])
            for c in self._candidates
            if self.cleaned_data.get(f"rank_{c.id}") is not None
        }
        return {"rankings": rankings}


class ScoreBallotForm(_CandidateBallotFormMixin, forms.Form):
    """Score each candidate on a configured scale; un-scored stays absent."""

    blank = forms.BooleanField(
        required=False,
        label=_("Vote blanc"),
        widget=forms.CheckboxInput(attrs={"class": "blank-check"}),
    )

    def __init__(
        self, *args, candidates=None, method_code=None, config=None, **kwargs
    ):
        super().__init__(
            *args, candidates=candidates, method_code=method_code, **kwargs
        )
        config = config or {}
        self.scale_min = config.get("scale_min", 0)
        self.scale_max = config.get("scale_max", 5)
        self.fields["blank"] = forms.BooleanField(
            required=False,
            label=_("Vote blanc"),
            widget=forms.CheckboxInput(attrs={"class": "blank-check"}),
        )
        for c in self._candidates:
            self.fields[f"score_{c.id}"] = forms.IntegerField(
                required=False,
                min_value=self.scale_min,
                max_value=self.scale_max,
                label=c.display_name,
                widget=forms.NumberInput(
                    attrs={
                        "min": self.scale_min,
                        "max": self.scale_max,
                        "placeholder": f"{self.scale_min}–{self.scale_max}",
                        "class": "num-input score-input",
                        "inputmode": "numeric",
                    }
                ),
                help_text=_("Note entre %(lo)s et %(hi)s")
                % {"lo": self.scale_min, "hi": self.scale_max},
            )

    def to_payload(self) -> dict:
        if self.cleaned_data["blank"]:
            return {"scores": {}, "blank": True}
        scores = {
            str(c.id): int(self.cleaned_data[f"score_{c.id}"])
            for c in self._candidates
            if self.cleaned_data.get(f"score_{c.id}") is not None
        }
        return {"scores": scores}


_GRADE_LABELS = {
    "reject": _("À rejeter"),
    "poor": _("Insuffisant"),
    "fair": _("Passable"),
    "good": _("Bien"),
    "excellent": _("Très bien"),
}


class MajorityJudgmentBallotForm(_CandidateBallotFormMixin, forms.Form):
    """Grade each candidate with a language; un-graded stays absent."""

    blank = forms.BooleanField(
        required=False,
        label=_("Vote blanc"),
        widget=forms.CheckboxInput(attrs={"class": "blank-check"}),
    )

    def __init__(
        self, *args, candidates=None, method_code=None, config=None, **kwargs
    ):
        super().__init__(
            *args, candidates=candidates, method_code=method_code, **kwargs
        )
        config = config or {}
        self.grade_levels = list(config.get("grade_levels", []))
        self.grade_choices = [
            (g, str(_GRADE_LABELS.get(g, g))) for g in self.grade_levels
        ]
        for c in self._candidates:
            self.fields[f"grade_{c.id}"] = forms.ChoiceField(
                required=False,
                choices=self.grade_choices,
                label=c.display_name,
                widget=forms.RadioSelect(attrs={"class": "choice-list grade-grid"}),
            )

    def to_payload(self) -> dict:
        if self.cleaned_data["blank"]:
            return {"grades": {}, "blank": True}
        grades = {
            str(c.id): self.cleaned_data[f"grade_{c.id}"]
            for c in self._candidates
            if self.cleaned_data.get(f"grade_{c.id}")
        }
        return {"grades": grades}
