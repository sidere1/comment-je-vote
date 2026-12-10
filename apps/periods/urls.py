"""Public site URLs (homepage and period namespaced routes)."""

from django.urls import path

from .views import HomeView, PeriodDetailView, PeriodResultsView

app_name = "periods"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("<slug:slug>/", PeriodDetailView.as_view(), name="period_detail"),
    path("<slug:slug>/results/", PeriodResultsView.as_view(), name="period_results"),
]
