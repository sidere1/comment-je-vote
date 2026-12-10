"""Public site URLs (homepage and period namespaced routes)."""

from django.urls import path

from .views import (
    AboutView,
    HomeView,
    LimitationsView,
    MethodDetailView,
    MethodologyView,
    PeriodDetailView,
    PeriodResultsDownloadView,
    PeriodResultsView,
    PrivacyView,
)

app_name = "periods"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path(
        "methodes/<slug:method_code>/",
        MethodDetailView.as_view(),
        name="method_detail",
    ),
    path("a-propos/", AboutView.as_view(), name="about"),
    path("methodologie/", MethodologyView.as_view(), name="methodology"),
    path("limites/", LimitationsView.as_view(), name="limitations"),
    path("confidentialite/", PrivacyView.as_view(), name="privacy"),
    path("<slug:slug>/", PeriodDetailView.as_view(), name="period_detail"),
    path("<slug:slug>/results/", PeriodResultsView.as_view(), name="period_results"),
    path(
        "<slug:slug>/results/download/",
        PeriodResultsDownloadView.as_view(),
        name="period_results_download",
    ),
]
