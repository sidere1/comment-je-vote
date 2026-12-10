"""Voting-period public views (to be implemented).

The public site lives mostly under the ``periods`` namespace: homepage,
two-round election, alternative methods and results.
"""

from django.views.generic import TemplateView


class HomeView(TemplateView):
    template_name = "home.html"
