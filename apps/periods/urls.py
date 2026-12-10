"""Public site URLs (homepage and period namespaced routes)."""

from django.urls import path

from .views import HomeView, PeriodDetailView

app_name = "periods"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("<slug:slug>/", PeriodDetailView.as_view(), name="period_detail"),
]
