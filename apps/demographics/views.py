"""Public anonymous demographics view (optional post-voting step)."""

from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.periods.models import VotingPeriod

from .forms import DemographicsForm
from .services import record_response


def submit_demographics(request, slug):
    """Handle the optional demographics questionnaire submission.

    Accepts POST only; a GET simply redirects back to the period page. The
    response is stored anonymously — no participant, ballot or session link.
    """
    get_object_or_404(VotingPeriod, slug=slug)
    form = DemographicsForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            record_response(form.demographics_payload())
            messages.success(
                request,
                _("Merci, votre réponse a bien été enregistrée."),
            )
        else:
            messages.error(
                request,
                _("Merci de vérifier les informations saisies."),
            )
    return HttpResponseRedirect(reverse("periods:period_detail", kwargs={"slug": slug}))
