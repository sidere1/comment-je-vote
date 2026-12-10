"""SEO & meta tags (Phase E4)."""

import pytest
from django.urls import reverse


def _make_period_published():
    from apps.periods.models import VotingPeriod
    from django.utils import timezone
    return VotingPeriod.objects.create(
        slug="seo-period",
        title="SEO period",
        status=VotingPeriod.Status.OPEN,
        starts_at=timezone.now() - timezone.timedelta(days=1),
        ends_at=timezone.now() + timezone.timedelta(days=7),
    )


@pytest.mark.django_db
def test_home_page_has_canonical_and_og_tags(client):
    response = client.get(reverse("periods:home"))
    html = response.content.decode()
    assert "rel=\"canonical\"" in html
    assert "property=\"og:type\" content=\"website\"" in html
    assert "property=\"og:url\"" in html
    assert "property=\"og:locale\" content=\"fr_FR\"" in html
    assert "name=\"twitter:card\" content=\"summary\"" in html


@pytest.mark.django_db
def test_hreflang_alternates_present_for_both_langs(client):
    response = client.get(reverse("periods:home"))
    html = response.content.decode()
    assert 'hreflang="fr"' in html
    assert 'hreflang="en"' in html


@pytest.mark.django_db
def test_robots_txt_served(client):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    assert "User-agent:" in response.content.decode()
    assert "Disallow: /admin/" in response.content.decode()


@pytest.mark.django_db
def test_sitemap_xml_lists_key_pages(client):
    _make_period_published()
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert "xmlns" in response.content.decode()
    assert "urlset" in response.content.decode()
    assert "periods:home" not in response.content.decode()  # names resolved to paths
    assert "/seo-period/" in response.content.decode()


@pytest.mark.django_db
def test_period_detail_has_canonical(client):
    _make_period_published()
    response = client.get(reverse("periods:period_detail", kwargs={"slug": "seo-period"}))
    assert response.status_code == 200
    assert "rel=\"canonical\"" in response.content.decode()


@pytest.mark.django_db
def test_og_description_uses_default(client):
    response = client.get(reverse("periods:home"))
    html = response.content.decode()
    assert 'property="og:description"' in html
    assert "plusieurs résultats possibles" in html
