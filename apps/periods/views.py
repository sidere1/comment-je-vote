"""Voting-period public views.

The public site lives mostly under the ``periods`` namespace: homepage,
and one page per voting period that lets a visitor cast their vote.

Currently wired end-to-end for the first (recommended) method, plurality.
Additional methods slot in on the same period page.
"""

from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.generic import TemplateView

from apps.ballots.forms import PluralityBallotForm
from apps.ballots.services import (
    BallotAlreadySubmitted,
    BallotSubmissionsClosed,
    submit_ballot,
)
from apps.participants.services import obtain_participant
from apps.periods.models import VotingPeriod
from apps.results.services import run_count
from apps.results.publication import (
    enabled_method_codes,
    method_is_ready_for_publication,
)


class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["periods"] = VotingPeriod.objects.filter(
            status__in=[
                VotingPeriod.Status.SCHEDULED,
                VotingPeriod.Status.OPEN,
            ]
        ).order_by("starts_at", "slug")
        return context


class PeriodDetailView(TemplateView):
    """One voting period: candidate list + the plurality ballot form."""

    template_name = "periods/period_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["period"] = self.get_period()
        return context

    def get_period(self) -> VotingPeriod:
        return get_object_or_404(
            VotingPeriod, slug=self.kwargs["slug"]
        )

    def get_candidates(self):
        return (
            self.get_period()
            .candidates.filter(status="active")
            .order_by("surname_sort_key", "display_name")
        )

    def get_ballot_form(self, data=None):
        return PluralityBallotForm(data=data, candidates=self.get_candidates())

    # -- GET ------------------------------------------------------------
    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        context["form"] = self.get_ballot_form()
        return self.render_to_response(context)

    # -- POST -----------------------------------------------------------
    def post(self, request, *args, **kwargs):
        period = self.get_period()
        form = self.get_ballot_form(data=request.POST)
        if form.is_valid():
            participant = obtain_participant(period, request)
            try:
                ballot, created = submit_ballot(
                    period,
                    participant,
                    "plurality",
                    "single",
                    form.to_payload(),
                    idempotency_key=self._idempotency_key(request),
                )
            except BallotAlreadySubmitted:
                messages.info(request, _("Vous avez déjà voté pour cette méthode."))
            except BallotSubmissionsClosed:
                messages.error(request, _("La période n'accepte plus de votes."))
            except Exception as exc:
                # Surface a validation failure (should not happen since the
                # form already validated) back onto the form.
                from apps.ballots.validation import BallotValidationError

                if isinstance(exc, BallotValidationError):
                    form.payload_error(exc)
                else:
                    raise
            else:
                messages.success(request, _("Votre vote a bien été enregistré."))
                return HttpResponseRedirect(self.get_success_url(period))

        context = self.get_context_data(**kwargs)
        context["form"] = form
        return self.render_to_response(context)

    def _idempotency_key(self, request) -> str | None:
        key = request.POST.get("idempotency_key")
        return key or None

    def get_success_url(self, period):
        return reverse("periods:period_detail", kwargs={"slug": period.slug}) + "?voted=1"


_METHOD_LABELS = {
    "plurality": _("Vote uninominal (un tour)"),
    "approval": _("Vote par approbation"),
    "irv": _("Vote alternatif (second choix)"),
    "score": _("Vote par note"),
    "majority_judgment": _("Jugement majoritaire"),
    "two_round": _("Scrutin à deux tours"),
}


class PeriodResultsView(TemplateView):
    """Count every enabled method for a period and show published results.

    Results below a method's publication threshold are shown as
    ``ready=False`` (not yet publishable). Counting always creates a fresh,
    immutable ``CalculationRun`` (it never overwrites history).
    """

    template_name = "periods/period_results.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        period = get_object_or_404(VotingPeriod, slug=self.kwargs["slug"])
        name_map = {str(pc.id): pc.display_name for pc in period.candidates.all()}
        results = [
            _summarise_method(period, code, run_count(period, code), name_map, _METHOD_LABELS)
            for code in enabled_method_codes(period)
        ]
        context.update({"period": period, "results": results})
        return context


def _summarise_method(period, method_code, run, name_map, labels):
    outcome = (run.result_payload or {}).get("outcome") or {}
    winner_id = outcome.get("winner")
    counts = outcome.get("counts") or []
    summary_counts = [
        {
            "name": name_map.get(str(c["candidate"])),
            "count": c.get("count"),
            "percentage": c.get("percentage"),
        }
        for c in counts
    ]
    return {
        "method_code": method_code,
        "label": labels.get(method_code, method_code),
        "ready": method_is_ready_for_publication(period, method_code),
        "run": run,
        "winner_name": name_map.get(str(winner_id)) if winner_id else None,
        "valid_ballots": outcome.get("valid_ballots"),
        "blank_ballots": outcome.get("blank_ballots"),
        "total_ballots": outcome.get("total_ballots"),
        "counts": summary_counts,
    }
