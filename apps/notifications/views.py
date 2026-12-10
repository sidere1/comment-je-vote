"""Public notification sign-up view."""

from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.periods.models import VotingPeriod

from .forms import NotifyMeForm
from .sending import enqueue


def create_notification_request(request, slug):
    """Handle the optional "notify me" form submission from a period page."""
    period = get_object_or_404(VotingPeriod, slug=slug)
    form = NotifyMeForm(request.POST or None)
    if form.is_valid():
        enqueue(period, form.cleaned_data["email"])
        messages.success(
            request,
            _("Vous serez notifié(e) par e-mail à la publication des résultats."),
        )
    else:
        messages.error(request, _("Merci de saisir une adresse e-mail valide."))
    return HttpResponseRedirect(reverse("periods:period_detail", kwargs={"slug": slug}))
