"""Phase 2C integration surface: manifest, match quote, allocation explanations."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pawdividend.app import create_app

INTENT = {"X-Sandbox-Intent": "demo"}
OPERATOR = {"X-Demo-User-Id": "usr_operator_1", **INTENT}
SPONSOR = {"X-Demo-User-Id": "usr_sponsor_1", **INTENT}
DONOR = {"X-Demo-User-Id": "usr_donor_1", **INTENT}


@pytest.fixture
def app(tmp_path: Path):
    return create_app(tmp_path / "seed.db")


def test_integration_manifest_declares_capabilities_and_limits(app):
    with TestClient(app) as c:
        assert c.get("/api/integration/v1/manifest").status_code in {401, 404}
        assert c.post("/api/session", headers=INTENT).status_code == 200
        payload = c.get("/api/integration/v1/manifest").json()
    assert payload["schema"] == "pawdividend.integration.v1"
    assert payload["live_fundraising_enabled"] is False
    assert "match_quote" in payload["capabilities"]
    assert any("currency" in item for item in payload["invariants"])
    assert payload["advisory"]["funding_coupling"] == "none"


def test_match_quote_equals_the_settled_match_and_writes_nothing(app):
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        assert c.post("/api/operator/needs/need_21/review", headers=OPERATOR, json={
            "decision": "approved", "note": "Integration review approval",
        }).status_code == 200
        quote = c.post("/api/integration/v1/match-quote", headers=OPERATOR, json={
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_21",
            "donor_amount_cents": 1_500,
        }).json()
        assert quote["written"] is False
        assert quote["match_cents"] == 1_500
        assert any("smallest of" in reason for reason in quote["reasons"])
        report_before = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        settled = c.post("/api/donor/contribute", headers=DONOR, json={
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_21",
            "currency": "MYR", "donor_amount_cents": 1_500,
            "idempotency_key": "integration-quote-check", "require_match": True,
        }).json()
        assert settled["contribution"]["matched_cents"] == quote["match_cents"]
        report_after = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        assert report_before["by_currency"]["MYR"]["total_needs_funded_cents"] != report_after["by_currency"]["MYR"]["total_needs_funded_cents"]


def test_match_quote_explains_zero_match_for_out_of_scope_campaign(app):
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        quote = c.post("/api/integration/v1/match-quote", headers=OPERATOR, json={
            "campaign_id": "cmp_us_demo_no_reversion", "need_id": "need_01",
            "donor_amount_cents": 500,
        }).json()
        assert quote["match_cents"] == 0
        assert quote["in_scope"] is False
        assert any("currency" in reason for reason in quote["reasons"])


def test_match_quote_rejects_unknown_resources(app):
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        missing = c.post("/api/integration/v1/match-quote", headers=OPERATOR, json={
            "campaign_id": "cmp_does_not_exist", "need_id": "need_01",
            "donor_amount_cents": 500,
        })
    assert missing.status_code == 400


def test_reversion_allocations_carry_a_readable_explanation(app):
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        created = c.post("/api/sponsor/campaigns", headers=SPONSOR, json={
            "title": "Explanation review pool", "sponsor_org_name": "Fictional review sponsor",
            "currency": "MYR", "jurisdiction_scope": "MY", "auto_reversion_consent": True,
            "committed_budget_cents": 9_900,
        }).json()["campaign"]["id"]
        settled = c.post(f"/api/operator/campaigns/{created}/expire-settle", headers=OPERATOR, json={
            "grant_authorized": True, "early_close_reason": "Explanation review close",
        }).json()
    assert settled["reversion_allocations"]
    for award in settled["reversion_allocations"]:
        assert "Documented welfare score" in award["explanation"]
        assert award["grant_cents"] > 0
