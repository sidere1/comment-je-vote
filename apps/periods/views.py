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
