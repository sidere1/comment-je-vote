"""Public anonymous demographics URLs (i18n-prefixed)."""

from django.urls import path

from .views import submit_demographics

app_name = "demographics"

urlpatterns = [
    path(
        "<slug:slug>/demographics/",
        submit_demographics,
        name="submit_demographics",
    ),
]
