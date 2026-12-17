"""Phase 1 sandbox comprehensive unit, concurrency, and regulatory compliance tests."""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from aifurgood.config import ADOPTION_DIR, PAWPULARITY_DIR, PROJECT_ROOT
from aifurgood.governance import scan_text_for_restricted_leaks
from pawdividend.app import create_app
from pawdividend.config import (
    PROTOTYPE_WATERMARK,
    LiveFundraisingDisabledError,
    assert_sandbox_only,
)
from pawdividend.intelligence import IntelligenceService
from pawdividend.payment_adapter import SimulatedPaymentAdapter
from pawdividend.privacy import PrivacyService, PrivacyViolationError


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_sandbox.db"
    app = create_app(db_path=db_path)
    with TestClient(app, headers={"X-Sandbox-Intent": "demo"}) as tc:
        assert tc.post("/api/session").status_code == 200
        yield tc


def test_live_operation_safety_locks(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_sandbox_only("sandbox")
    with pytest.raises(LiveFundraisingDisabledError):
        assert_sandbox_only("live")

    monkeypatch.setenv("PAWDIVIDEND_LIVE_MODE", "1")
    with pytest.raises(LiveFundraisingDisabledError):
        assert_sandbox_only("sandbox")
    monkeypatch.delenv("PAWDIVIDEND_LIVE_MODE", raising=False)

    with pytest.raises(ValueError):
        SimulatedPaymentAdapter(mode="sandbox", api_key="sk_live_forbidden_test_key")


def test_intelligence_fallback_and_no_sterilization_penalty() -> None:
    intel = IntelligenceService()
    full_score = intel.score_profile_and_need(
        species="Dog",
        age_months=42.0,
        is_mixed_breed=True,
        sterilized_or_vaccinated=True,
        image_path=None,
    )
    missing_score = intel.score_profile_and_need(
        species=None,
        age_months=None,
        is_mixed_breed=None,
        sterilized_or_vaccinated=False,
        image_path=None,
    )
    assert full_score["uncertainty_and_missingness"]["human_review_required"] is True
    assert missing_score["uncertainty_and_missingness"]["fallback_used"] is True
    assert "species" in missing_score["uncertainty_and_missingness"]["missing_fields"]
    assert "portrait_photo" in missing_score["uncertainty_and_missingness"]["missing_fields"]

    # Responsible preventive medical care NEVER subtracts from welfare score or adds risk penalty
    w_ster = intel.evaluate_documented_welfare_need(
        expense_category="medical_treatment",
        target_cents=25_000,
        urgency_tier="medium",
        has_supporting_doc=True,
        sterilized_or_vaccinated=True,
    )
    w_unster = intel.evaluate_documented_welfare_need(
        expense_category="medical_treatment",
        target_cents=25_000,
        urgency_tier="medium",
        has_supporting_doc=True,
        sterilized_or_vaccinated=False,
    )
    assert w_ster["responsible_care_penalty_applied"] == 0.0
    assert w_ster["documented_welfare_need_score"] >= w_unster["documented_welfare_need_score"]


def test_rbac_authorization_and_organization_safeguards(client: TestClient) -> None:
    # Donor MUST be denied operator and sponsor actions
    r_op = client.post(
        "/api/operator/needs/need_21/review",
        headers={"X-Demo-User-Id": "usr_donor_1"},
        json={"decision": "approved", "note": "unauthorized"},
    )
    assert r_op.status_code == 403

    r_sp = client.post(
        "/api/sponsor/campaigns",
        headers={"X-Demo-User-Id": "usr_donor_1"},
        json={
            "sponsor_org_name": "Invalid Donor Campaign",
            "title": "Blocked",
            "committed_budget_cents": 10_000,
            "currency": "MYR",
        },
    )
    assert r_sp.status_code == 403

    # Independent rescuer cannot claim tax-exempt 501(c)(3) / 44(6) status
    r_ind = client.post(
        "/api/operator/organizations",
        headers={"X-Demo-User-Id": "usr_operator_1"},
        json={
            "legal_name": "Solo Helper Collective",
            "entity_type": "independent_rescuer",
            "jurisdiction": "MY",
            "currency": "MYR",
            "registration_type": "INDIVIDUAL",
            "registration_number": "SIM-IND-1",
            "tax_status": "44(6) Approved Tax Exempt",
            "state_region": "Penang",
            "administering_charity_id": "org_kl_paws",
        },
    )
    assert r_ind.status_code == 400

    # New org defaults unverified & official_tax_receipts_enabled == 0; enabling official receipts fails
    r_new = client.post(
        "/api/operator/organizations",
        headers={"X-Demo-User-Id": "usr_operator_1"},
        json={
            "legal_name": "New Safe Haven Demo",
            "entity_type": "registered_charity",
            "jurisdiction": "US",
            "currency": "USD",
            "registration_type": "STATE_NONPROFIT",
            "registration_number": "SIM-US-555",
            "tax_status": "Unverified",
            "state_region": "Texas",
        },
    )
    assert r_new.status_code == 200
    new_org = r_new.json()["organization"]
    assert new_org["verification_status"] == "unverified"
    assert new_org["official_tax_receipts_enabled"] == 0

    r_lock = client.post(
        f"/api/operator/organizations/{new_org['id']}/verify",
        headers={"X-Demo-User-Id": "usr_operator_1"},
        json={
            "status": "verified",
            "evidence_note": "Attempt tax receipt unlock",
            "enable_official_tax_receipts": True,
        },
    )
    assert r_lock.status_code == 400


def test_contributions_receipt_separation_idempotency_and_refund_chain(client: TestClient) -> None:
    # 1. Successful contribution + idempotent replay
    payload = {
        "campaign_id": "cmp_malaysia_overlooked",
        "currency": "MYR",
        "need_id": "need_01",
        "donor_amount_cents": 5_000,
        "idempotency_key": "test-idem-key-001",
        "payment_outcome": "settled",
    }
    r1 = client.post("/api/donor/contribute", headers={"X-Demo-User-Id": "usr_donor_2"}, json=payload)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["idempotent_replay"] is False
    assert d1["contribution"]["matched_cents"] == 5_000
    # Strict Amendment check: donor receipt MUST exclude sponsor match from personal gift
    assert d1["receipt"]["donor_gift_cents"] == 5_000
    assert d1["receipt"]["sponsor_match_info_cents"] == 5_000
    assert PROTOTYPE_WATERMARK in d1["receipt"]["watermark"]
    assert d1["receipt"]["official_tax_receipt"] == 0

    r2 = client.post("/api/donor/contribute", headers={"X-Demo-User-Id": "usr_donor_2"}, json=payload)
    assert r2.status_code == 200
    assert r2.json()["idempotent_replay"] is True
    assert r2.json()["contribution"]["id"] == d1["contribution"]["id"]

    # 2. Failed & canceled transactions issue zero receipt & zero match
    r_fail = client.post(
        "/api/donor/contribute",
        headers={"X-Demo-User-Id": "usr_donor_2"},
        json={**payload, "idempotency_key": "test-fail-001", "payment_outcome": "failed"},
    )
    assert r_fail.status_code == 200
    assert r_fail.json()["receipt"] is None
    assert r_fail.json()["contribution"]["matched_cents"] == 0

    # 3. Designation protection: exceeding remaining target MUST fail with 409 (never redirect)
    r_over = client.post(
        "/api/donor/contribute",
        headers={"X-Demo-User-Id": "usr_donor_2"},
        json={**payload, "idempotency_key": "test-over-001", "donor_amount_cents": 9_000_000},
    )
    assert r_over.status_code == 409

    # 4. Refund generates correction notice & balances annual statement
    cid = d1["contribution"]["id"]
    r_ref = client.post(
        f"/api/operator/contributions/{cid}/refund-or-reverse",
        headers={"X-Demo-User-Id": "usr_operator_1"},
        json={"kind": "reversal", "reason": "Chargeback test"},
    )
    assert r_ref.status_code == 200
    corr = r_ref.json()["correction_receipt"]
    assert corr["receipt_type"] == "correction_notice"
    assert corr["supersedes_receipt_id"] == d1["receipt"]["id"]
    assert corr["donor_gift_cents"] == -5_000

    stmt = client.get(f"/api/donor/annual-statement/{datetime.now(timezone.utc).year}", headers={"X-Demo-User-Id": "usr_donor_2"}).json()
    assert stmt["net_personal_gifts_cents"].get("MYR", 0) == 0


def test_reversion_consent_ineligible_protection_and_concurrent_race(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "race.db")
    with TestClient(app, headers={"X-Sandbox-Intent": "demo"}) as tc:
        assert tc.post("/api/session").status_code == 200
        # Unconsented US campaign expires -> zero reversion grants!
        r_no_cons = tc.post(
            "/api/operator/campaigns/cmp_us_demo_no_reversion/expire-settle",
            headers={"X-Demo-User-Id": "usr_operator_1"},
            json={"grant_authorized": True, "early_close_reason": "Explicit simulated close for regression"},
        )
        assert r_no_cons.status_code == 200
        cmp_us = r_no_cons.json()["campaign"]
        assert cmp_us["reverted_grant_cents"] == 0
        assert cmp_us["unallocated_retained_cents"] == 30_000  # 40k - 10k matched

        # Create a giant consented campaign in narrow scope ("Johor") where ONLY an unverified org exists!
        # Surplus MUST stay unallocated_retained_cents and NEVER go to need_20 (unverified org).
        r_narrow = tc.post(
            "/api/sponsor/campaigns",
            headers={"X-Demo-User-Id": "usr_sponsor_1"},
            json={
                "sponsor_org_name": "Scope Guard Sponsor",
                "title": "Johor Only Unverified Protection Check",
                "currency": "MYR",
                "jurisdiction_scope": "MY",
                "eligible_states": ["Johor"],
                "eligible_categories": ["ALL"],
                "committed_budget_cents": 25_000,
                "max_match_per_contrib_cents": 5_000,
                "auto_reversion_consent": True,
            },
        )
        assert r_narrow.status_code == 200
        narrow_id = r_narrow.json()["campaign"]["id"]
        r_settle = tc.post(
            f"/api/operator/campaigns/{narrow_id}/expire-settle",
            headers={"X-Demo-User-Id": "usr_operator_1"},
            json={"grant_authorized": True, "early_close_reason": "Explicit simulated close for regression"},
        )
        assert r_settle.status_code == 200
        assert r_settle.json()["campaign"]["reverted_grant_cents"] == 0
        assert r_settle.json()["campaign"]["unallocated_retained_cents"] == 25_000
        assert r_settle.json()["retention_reason"] == "unallocated_ineligible_retained"

        # Race 16 concurrent threads contributing against simultaneous campaign expiration!
        def _contrib(i: int) -> int:
            resp = tc.post(
                "/api/donor/contribute",
                headers={"X-Demo-User-Id": "usr_donor_1"},
                json={
                    "campaign_id": "cmp_malaysia_overlooked",
                    "currency": "MYR",
                    "need_id": "need_04",
                    "donor_amount_cents": 1_000,
                    "idempotency_key": f"race-key-{i}",
                },
            )
            return resp.status_code

        with ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(_contrib, idx) for idx in range(12)]
            futs.append(
                ex.submit(
                    lambda: tc.post(
                        "/api/operator/campaigns/cmp_malaysia_overlooked/expire-settle",
                        headers={"X-Demo-User-Id": "usr_operator_1"},
                        json={"grant_authorized": True, "early_close_reason": "Explicit simulated close for regression"},
                    ).status_code
                )
            )
            statuses = [f.result() for f in futs]
        assert all(s in (200, 409) for s in statuses)

        rec = tc.get("/api/operator/reconcile", headers={"X-Demo-User-Id": "usr_operator_1"}).json()
        assert rec["invariant_zero_overspend"] is True
        assert rec["invariant_charitable_net_matches_needs"] is True
        # Separate admin allowance remains segregated in platform_operating bucket
        assert rec["by_currency"]["MYR"]["buckets"]["platform_operating"]["net_cents"] > 0

        # Exports & audit log
        csv_resp = tc.get("/api/operator/export/csv", headers={"X-Demo-User-Id": "usr_operator_1"})
        assert csv_resp.status_code == 200
        assert "platform_operating" in csv_resp.text


def test_privacy_encryption_prohibited_pii_and_erasure_and_reset(client: TestClient) -> None:
    ps = PrivacyService()
    cipher = ps.encrypt_metadata("contact:fictional_demo")
    assert cipher != "contact:fictional_demo"
    assert ps.decrypt_metadata(cipher) == "contact:fictional_demo"

    with pytest.raises(PrivacyViolationError):
        PrivacyService.validate_no_prohibited_pii({"bio": "NRIC 900101-14-5521"})
    with pytest.raises(PrivacyViolationError):
        PrivacyService.validate_no_prohibited_pii({"ssn": "123-45-6789"})

    # API blocks PII pattern in rescuer intake
    r_bad = client.post(
        "/api/rescuer/animals",
        headers={"X-Demo-User-Id": "usr_rescuer_1"},
        json={
            "organization_id": "org_kl_paws",
            "fictional_name": "Bad PII Test",
            "bio_summary": "MyKad 880505-10-4433",
        },
    )
    assert r_bad.status_code == 400

    # Export + retention-aware erasure keeps financial reconciliation intact
    exp = client.get("/api/privacy/export", headers={"X-Demo-User-Id": "usr_donor_1"})
    assert exp.status_code == 200
    assert exp.json()["retention_policy"]["retention_days"] == 2555

    erased = client.post("/api/privacy/erase", headers={"X-Demo-User-Id": "usr_donor_1"})
    assert erased.status_code == 200
    assert "ERASED_USER" in erased.json()["anonymized_label"]

    rec = client.get("/api/operator/reconcile", headers={"X-Demo-User-Id": "usr_operator_1"}).json()
    assert rec["invariant_zero_overspend"] is True
    assert rec["invariant_charitable_net_matches_needs"] is True

    # Deterministic reset restores user cleanly
    rst = client.post("/api/admin/reset-demo", headers={"X-Demo-User-Id": "usr_operator_1"})
    assert rst.status_code == 200
    assert client.get("/api/operator/reconcile", headers={"X-Demo-User-Id": "usr_operator_1"}).json()["reconciled_exact"]


def test_phase1_src_and_artifacts_have_no_competition_leaks() -> None:
    import pandas as pd

    ad_train = pd.read_csv(ADOPTION_DIR / "train" / "train.csv", usecols=["PetID", "RescuerID"])
    pw_train = pd.read_csv(PAWPULARITY_DIR / "train.csv", usecols=["Id"])
    forbidden = set(ad_train["PetID"].astype(str).head(250)) | set(ad_train["RescuerID"].astype(str).head(250)) | set(pw_train["Id"].astype(str).head(250))

    for p in (PROJECT_ROOT / "src" / "pawdividend").rglob("*"):
        if p.is_file() and p.suffix.lower() in {".py", ".json", ".html", ".css", ".js"}:
            txt = p.read_text(encoding="utf-8")
            assert scan_text_for_restricted_leaks(txt, forbidden_ids=forbidden) == [], f"Leak in {p}"
