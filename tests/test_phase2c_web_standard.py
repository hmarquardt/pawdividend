"""Phase 2C web-standard regressions: headers, metadata, 404, robots/sitemap, analytics."""

from __future__ import annotations

import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from pawdividend.app import create_app
from pawdividend.config import CANONICAL_ORIGIN, STATIC_DIR

INTENT = {"X-Sandbox-Intent": "demo"}


@pytest.fixture
def app(tmp_path: Path):
    return create_app(db_path=tmp_path / "seed.db")


def test_workspace_api_and_shell_carry_hardened_headers(app):
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        api = c.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"})
        shell = c.get("/")
        for response in (api, shell):
            headers = response.headers
            assert headers["x-frame-options"] == "DENY"
            assert headers["x-content-type-options"] == "nosniff"
            assert headers["referrer-policy"] == "no-referrer"
            assert "frame-ancestors 'none'" in headers["content-security-policy"]
            assert "unsafe-eval" not in headers["content-security-policy"]
            assert "camera=()" in headers["permissions-policy"]
            assert headers["cross-origin-opener-policy"] == "same-origin"
            assert headers["cross-origin-resource-policy"] == "same-origin"
        assert api.headers["cache-control"] == "no-store"
        assert api.headers["x-robots-tag"] == "noindex, nofollow"
        assert "img-src 'self' data:" in api.headers["content-security-policy"]


def test_hsts_only_on_https(app):
    with TestClient(app) as c:
        plain = c.get("/api/health")
        assert "strict-transport-security" not in plain.headers
        proxied = c.get("/api/health", headers={"X-Forwarded-Proto": "https"})
        assert proxied.headers["strict-transport-security"] == "max-age=31536000"


def test_shell_metadata_and_structure(app):
    with TestClient(app) as c:
        html = c.get("/").text
    assert '<html lang="en">' in html
    assert '<meta charset="UTF-8">' in html
    assert 'name="viewport"' in html
    assert html.count("<h1") == 1
    assert 'href="#main"' in html and 'id="main"' in html
    assert "<footer" in html
    assert 'rel="icon" type="image/svg+xml" href="data:image/svg+xml,' in html
    assert f'<link rel="canonical" href="{CANONICAL_ORIGIN}/">' in html
    for tag in ("og:type", "og:site_name", "og:title", "og:description", "og:url", "og:image",
                "og:image:width", "og:image:height", "og:image:alt"):
        assert f'property="{tag}"' in html
    for tag in ("twitter:card", "twitter:title", "twitter:description", "twitter:image",
                "twitter:image:alt"):
        assert f'name="{tag}"' in html
    assert 'name="twitter:card" content="summary_large_image"' in html
    assert f'content="{CANONICAL_ORIGIN}/static/social-card.png"' in html
    assert "Elastic Banana" in html
    assert "<!-- CFLAB_ANALYTICS -->" not in html


def test_analytics_inert_locally_and_absent_from_404(app, monkeypatch):
    monkeypatch.setenv("PAWDIVIDEND_ANALYTICS_SITE_ID", "as_TestSite12345678")
    with TestClient(app) as c:
        local_html = c.get("/").text  # "testserver" is treated as a local host
        missing = c.get("/no-such-page")
    assert "analytics.js" not in local_html
    assert missing.status_code == 404
    assert missing.headers["content-type"].startswith("text/html")
    body = missing.text
    assert 'name="robots" content="noindex, nofollow"' in body
    assert "analytics" not in body.lower()
    assert "data:image/svg+xml," in body
    assert 'href="/"' in body


def test_analytics_site_id_validation(monkeypatch):
    from pawdividend.config import analytics_site_id_from_env

    monkeypatch.setenv("PAWDIVIDEND_ANALYTICS_SITE_ID", "not-a-site-id")
    assert analytics_site_id_from_env() == ""
    monkeypatch.setenv("PAWDIVIDEND_ANALYTICS_SITE_ID", "as_AbCdEf12345678")
    assert analytics_site_id_from_env() == "as_AbCdEf12345678"
    monkeypatch.delenv("PAWDIVIDEND_ANALYTICS_SITE_ID")
    assert analytics_site_id_from_env() == ""


def test_unknown_api_route_is_json(app):
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        response = c.get("/api/definitely-missing", headers={"X-Demo-User-Id": "usr_donor_1"})
    assert response.status_code in {401, 404}
    assert response.headers["content-type"].startswith("application/json")


def test_robots_sitemap_version(app):
    with TestClient(app) as c:
        robots = c.get("/robots.txt")
        sitemap = c.get("/sitemap.xml")
        version = c.get("/version.json")
    assert robots.status_code == 200
    assert f"Sitemap: {CANONICAL_ORIGIN}/sitemap.xml" in robots.text
    assert "Disallow: /api/" in robots.text
    assert sitemap.status_code == 200
    root = ET.fromstring(sitemap.text)
    locs = [el.text for el in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert locs == [f"{CANONICAL_ORIGIN}/"]
    assert version.json()["project"] == "pawdividend"
    assert version.json()["live_fundraising_enabled"] is False
    assert version.headers["cache-control"] == "no-store"


def test_social_card_and_icons_are_real_raster_assets():
    with Image.open(STATIC_DIR / "social-card.png") as card:
        assert card.size == (1200, 630)
        assert card.format == "PNG"
    manifest = json.loads((STATIC_DIR / "manifest.json").read_text())
    for icon in manifest["icons"]:
        name = icon["src"].rsplit("/", 1)[-1]
        with Image.open(STATIC_DIR / name) as image:
            assert image.format == "PNG"
            assert f"{image.size[0]}x{image.size[1]}" == icon["sizes"]


def test_analytics_client_is_cookieless_and_captures_all_utm():
    script = (STATIC_DIR / "analytics.js").read_text()
    for key in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"):
        assert key in script
    assert "doNotTrack" in script and "globalPrivacyControl" in script
    assert "localStorage" not in script
    assert "document.cookie" not in script
    assert "analytics.aismallbizguru.com/collect" in script
    for vendor in ("googletagmanager", "google-analytics", "plausible", "mixpanel", "posthog"):
        assert vendor not in script

