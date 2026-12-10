"""Public site URLs (homepage and period namespaced routes)."""

from django.urls import path

from .views import HomeView

app_name = "periods"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
]
