"""Reproduce Phase 2A Critical, High, and key Medium defects against the unmodified Phase 1 codebase."""

from __future__ import annotations

import json
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from aifurgood.austin_validation import _construct_episodes
from aifurgood.config import EXTERNAL_DATA_DIR, PROJECT_ROOT
from aifurgood.governance import save_json, utc_now_iso
from pawdividend.app import create_app
from pawdividend.charity_admin import CharityAdminService
from pawdividend.config import STATIC_DIR
from pawdividend.db import connect_db
from pawdividend.demo_data import reset_demo_database
from pawdividend.intelligence import IntelligenceService
from pawdividend.ledger import AccountingLedger
from pawdividend.payment_adapter import SimulatedPaymentAdapter
from pawdividend.receipts import ReceiptService


def reproduce_all() -> dict[str, object]:
    results: dict[str, object] = {"generated_utc": utc_now_iso(), "findings": {}}
    findings = results["findings"]
    assert isinstance(findings, dict)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # SEC-01, SEC-02, SEC-03, SEC-04, SEC-05
        app = create_app(db_path=tmp / "sec.db")
        with TestClient(app) as client_a, TestClient(app) as client_b:
            r_cmp = client_a.post(
                "/api/sponsor/campaigns",
                headers={"X-Demo-User-Id": "usr_sponsor_1"},
                json={
                    "sponsor_org_name": "Probe Sponsor A",
                    "title": "SEC01 Cross-Client Leak Probe",
                    "currency": "MYR",
                    "jurisdiction_scope": "MY",
                    "eligible_states": ["Selangor"],
                    "eligible_categories": ["ALL"],
                    "committed_budget_cents": 10_000,
                    "max_match_per_contrib_cents": 5_000,
                },
            )
            cmp_id = r_cmp.json()["campaign"]["id"]
            boot_b = client_b.get("/api/bootstrap").json()
            seen_by_b = any(c["id"] == cmp_id for c in boot_b["campaigns"])
            findings["SEC-01"] = {
                "reproduced": seen_by_b,
                "campaign_created_by_client_a": cmp_id,
                "visible_to_independent_client_b": seen_by_b,
            }

            # SEC-02: global bootstrap & rescuer creating animal for unrelated US org
            r_cross_org = client_a.post(
                "/api/rescuer/animals",
                headers={"X-Demo-User-Id": "usr_rescuer_1"},
                json={
                    "organization_id": "org_us_austin_demo",
                    "fictional_name": "Unauthorized Org Animal",
                    "species": "Dog",
                    "age_months": 24.0,
                    "state_region": "Texas",
                    "bio_summary": "Created across org boundary by MY rescuer.",
                },
            )
            findings["SEC-02"] = {
                "reproduced": r_cross_org.status_code == 200 and len(boot_b["recent_contributions"]) > 0,
                "bootstrap_exposes_other_users_contributions": len(boot_b["recent_contributions"]),
                "rescuer_created_animal_in_foreign_org_status": r_cross_org.status_code,
            }

            # SEC-03: reset wipes client A's newly created campaign for client B
            r_rst = client_b.post("/api/admin/reset-demo", headers={"X-Demo-User-Id": "usr_operator_1"})
            boot_a_after = client_a.get("/api/bootstrap").json()
            wiped_for_a = not any(c["id"] == cmp_id for c in boot_a_after["campaigns"])
            findings["SEC-03"] = {
                "reproduced": r_rst.status_code == 200 and wiped_for_a,
                "reset_status": r_rst.status_code,
                "client_a_campaign_wiped_by_client_b_reset": wiped_for_a,
            }

            # SEC-04: untrusted relative image path escapes DEMO_IMAGES_DIR (4 levels up reaches project root)
            r_path = client_a.post(
                "/api/rescuer/animals",
                headers={"X-Demo-User-Id": "usr_rescuer_1"},
                json={
                    "organization_id": "org_kl_paws",
                    "fictional_name": "Path Traversal Probe",
                    "species": "Dog",
                    "age_months": 24.0,
                    "state_region": "Selangor",
                    "bio_summary": "Testing uncontained image filename.",
                    "image_filename": "../../../../artifacts/public/figures/adoption_key_features.png",
                },
            )
            r_non_img = client_a.post(
                "/api/rescuer/animals",
                headers={"X-Demo-User-Id": "usr_rescuer_1"},
                json={
                    "organization_id": "org_kl_paws",
                    "fictional_name": "Error Disclosure Probe",
                    "species": "Dog",
                    "age_months": 24.0,
                    "state_region": "Selangor",
                    "bio_summary": "Testing raw exception forwarding on non-image path.",
                    "image_filename": "../../../../pyproject.toml",
                },
            )
            findings["SEC-04"] = {
                "reproduced": (
                    r_path.status_code == 200
                    and r_path.json()["animal"]["image_filename"] is not None
                    and r_non_img.status_code == 500
                ),
                "traversal_image_status": r_path.status_code,
                "stored_image_filename": r_path.json()["animal"]["image_filename"],
                "non_image_traversal_status": r_non_img.status_code,
                "non_image_raw_error_detail": r_non_img.json().get("detail"),
            }

            # SEC-05: no request size limit / no session isolation / unbounded bootstrap
            app_src = (PROJECT_ROOT / "src" / "pawdividend" / "app.py").read_text(encoding="utf-8")
            findings["SEC-05"] = {
                "reproduced": ("RateLimit" not in app_src and "413" not in app_src),
                "has_body_size_guard": "413" in app_src,
                "has_rate_limit": "429" in app_src,
            }

        # FIN-01: Currency mixing
        db_fin1 = tmp / "fin1.db"
        reset_demo_database(db_fin1)
        conn = connect_db(db_fin1)
        lock = threading.Lock()
        ledger = AccountingLedger(conn, lock, SimulatedPaymentAdapter("sandbox"), ReceiptService(conn, lock))
        sp = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_sponsor_1'").fetchone())
        d1 = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
        op = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_operator_1'").fetchone())

        before_funded = int(conn.execute("SELECT funded_cents FROM funding_needs WHERE id = 'need_01'").fetchone()["funded_cents"])
        cmp_usd = ledger.create_campaign(
            sponsor_user=sp,
            sponsor_org_name="USD Probe",
            title="USD Campaign Covering MY",
            currency="USD",
            jurisdiction_scope="MY",
            eligible_states=["Selangor"],
            eligible_categories=["ALL"],
            committed_budget_cents=5_000,
            max_match_per_contrib_cents=1_000,
            auto_reversion_consent=True,
        )
        res_usd = ledger.process_contribution(
            donor_user=d1,
            campaign_id=cmp_usd["id"],
            need_id="need_01",
            donor_amount_cents=100,
            idempotency_key="fin01-usd",
        )
        res_myr = ledger.process_contribution(
            donor_user=d1,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_01",
            donor_amount_cents=100,
            idempotency_key="fin01-myr",
        )
        after_funded = int(conn.execute("SELECT funded_cents FROM funding_needs WHERE id = 'need_01'").fetchone()["funded_cents"])
        rec1 = ledger.reconcile()
        findings["FIN-01"] = {
            "reproduced": (after_funded - before_funded == 400) and rec1["invariant_zero_overspend"] and rec1["invariant_charitable_net_matches_needs"],
            "usd_matched": res_usd["contribution"]["matched_cents"],
            "myr_matched": res_myr["contribution"]["matched_cents"],
            "single_funded_cents_delta_mixing_usd_and_myr": after_funded - before_funded,
            "reconcile_invariant_zero_overspend": rec1["invariant_zero_overspend"],
            "reconcile_invariant_charitable_net_matches_needs": rec1["invariant_charitable_net_matches_needs"],
        }
        conn.close()

        # FIN-02: Expiration ignored at contribution time + early close allowed silently
        db_fin2 = tmp / "fin2.db"
        reset_demo_database(db_fin2)
        conn2 = connect_db(db_fin2)
        lock2 = threading.Lock()
        ledger2 = AccountingLedger(conn2, lock2, SimulatedPaymentAdapter("sandbox"), ReceiptService(conn2, lock2))
        d1 = dict(conn2.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
        yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        conn2.execute("UPDATE campaigns SET expires_at = ? WHERE id = 'cmp_malaysia_overlooked'", (yesterday,))
        conn2.commit()
        exp_contrib = ledger2.process_contribution(
            donor_user=d1,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_01",
            donor_amount_cents=100,
            idempotency_key="fin02-expired-gift",
        )
        findings["FIN-02"] = {
            "reproduced": exp_contrib["contribution"]["matched_cents"] == 100,
            "expired_campaign_matched_cents": exp_contrib["contribution"]["matched_cents"],
        }
        conn2.close()

        # FIN-03: Administering charity suspension does not propagate
        db_fin3 = tmp / "fin3.db"
        reset_demo_database(db_fin3)
        conn3 = connect_db(db_fin3)
        lock3 = threading.Lock()
        admin3 = CharityAdminService(conn3, lock3)
        ledger3 = AccountingLedger(conn3, lock3, SimulatedPaymentAdapter("sandbox"), ReceiptService(conn3, lock3))
        op3 = dict(conn3.execute("SELECT * FROM users WHERE id = 'usr_operator_1'").fetchone())
        d1_3 = dict(conn3.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
        admin3.verify_organization(
            org_id="org_kl_paws",
            operator_user=op3,
            status="suspended",
            evidence_note="Audit suspension propagation probe",
        )
        susp_contrib = ledger3.process_contribution(
            donor_user=d1_3,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_03",
            donor_amount_cents=100,
            idempotency_key="fin03-suspended-adm",
        )
        settle3 = ledger3.expire_and_settle_campaign(
            campaign_id="cmp_malaysia_overlooked",
            operator_user=op3,
            grant_authorized=True,
        )
        penang_grants = [a for a in settle3["reversion_allocations"] if a["organization_id"] == "org_penang_ind"]
        findings["FIN-03"] = {
            "reproduced": susp_contrib["contribution"]["matched_cents"] == 100 and len(penang_grants) > 0,
            "suspended_adm_charity_matched_cents": susp_contrib["contribution"]["matched_cents"],
            "reversion_grants_awarded_to_penang_ind": len(penang_grants),
        }
        conn3.close()

        # FIN-04: Post-close refund strands sponsor pool
        db_fin4 = tmp / "fin4.db"
        reset_demo_database(db_fin4)
        conn4 = connect_db(db_fin4)
        lock4 = threading.Lock()
        ledger4 = AccountingLedger(conn4, lock4, SimulatedPaymentAdapter("sandbox"), ReceiptService(conn4, lock4))
        op4 = dict(conn4.execute("SELECT * FROM users WHERE id = 'usr_operator_1'").fetchone())
        d1_4 = dict(conn4.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
        c_post = ledger4.process_contribution(
            donor_user=d1_4,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_01",
            donor_amount_cents=100,
            idempotency_key="fin04-preclose",
        )
        ledger4.expire_and_settle_campaign(
            campaign_id="cmp_malaysia_overlooked",
            operator_user=op4,
            grant_authorized=True,
        )
        ledger4.refund_or_reverse_contribution(
            contribution_id=c_post["contribution"]["id"],
            operator_user=op4,
            kind="refund",
            reason="Post-close refund probe",
        )
        rec4 = ledger4.reconcile()
        cmp_rec = next(c for c in rec4["campaigns"] if c["campaign_id"] == "cmp_malaysia_overlooked")
        replay_settle = ledger4.expire_and_settle_campaign(
            campaign_id="cmp_malaysia_overlooked",
            operator_user=op4,
            grant_authorized=True,
        )
        findings["FIN-04"] = {
            "reproduced": cmp_rec["remaining_pool_cents"] == 100 and cmp_rec["reconciled_exact"] is True,
            "closed_campaign_stranded_pool_cents": cmp_rec["remaining_pool_cents"],
            "reconciled_exact_reported": cmp_rec["reconciled_exact"],
            "replay_close_already_settled": replay_settle["already_settled"],
        }
        conn4.close()

        # FIN-05 & FIN-06
        db_fin5 = tmp / "fin5.db"
        reset_demo_database(db_fin5)
        conn5 = connect_db(db_fin5)
        lock5 = threading.Lock()
        ledger5 = AccountingLedger(conn5, lock5, SimulatedPaymentAdapter("sandbox"), ReceiptService(conn5, lock5))
        op5 = dict(conn5.execute("SELECT * FROM users WHERE id = 'usr_operator_1'").fetchone())
        d1_5 = dict(conn5.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
        sp5 = dict(conn5.execute("SELECT * FROM users WHERE id = 'usr_sponsor_1'").fetchone())

        first = ledger5.process_contribution(
            donor_user=d1_5,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_01",
            donor_amount_cents=100,
            idempotency_key="fin05-key",
        )
        mismatch_replay = ledger5.process_contribution(
            donor_user=d1_5,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_01",
            donor_amount_cents=500,
            idempotency_key="fin05-key",
        )
        # require_match=True filling exact remaining need (need_01 has 32000 target, 16000 seeded + 200 = 16200 -> rem 15800)
        rem_01 = int(conn5.execute("SELECT target_cents - funded_cents AS rem FROM funding_needs WHERE id = 'need_01'").fetchone()["rem"])
        zero_room_match = ledger5.process_contribution(
            donor_user=d1_5,
            campaign_id="cmp_malaysia_overlooked",
            need_id="need_01",
            donor_amount_cents=rem_01,
            idempotency_key="fin05-zero-room",
            require_match=True,
        )
        findings["FIN-05"] = {
            "reproduced": (mismatch_replay["contribution"]["donor_amount_cents"] == 100 and zero_room_match["contribution"]["matched_cents"] == 0),
            "mismatched_replay_returned_original_100": mismatch_replay["contribution"]["donor_amount_cents"],
            "require_match_settled_with_zero_match": zero_room_match["contribution"]["matched_cents"],
        }

        # FIN-06: grant_authorized=False terminates as expired_settled
        cmp_noauth = ledger5.create_campaign(
            sponsor_user=sp5,
            sponsor_org_name="NoAuth Probe",
            title="NoAuth Close Probe",
            currency="MYR",
            jurisdiction_scope="MY",
            eligible_states=["Selangor"],
            eligible_categories=["ALL"],
            committed_budget_cents=5_000,
            auto_reversion_consent=True,
        )
        res_noauth = ledger5.expire_and_settle_campaign(
            campaign_id=cmp_noauth["id"],
            operator_user=op5,
            grant_authorized=False,
        )
        findings["FIN-06"] = {
            "reproduced": res_noauth["campaign"]["status"] == "expired_settled",
            "status_when_grant_not_authorized": res_noauth["campaign"]["status"],
            "retention_reason": res_noauth["retention_reason"],
        }
        conn5.close()

    # SCI-01: pre-fold frequency thresholding & OneHotEncoder fit on merged df
    mod_src = (PROJECT_ROOT / "src" / "aifurgood" / "models_adoption.py").read_text(encoding="utf-8")
    findings["SCI-01"] = {
        "reproduced": ("ohe_static.fit_transform(merged" in mod_src and "blocks = _build_base_features(df, aux_df)" in mod_src),
        "pre_split_ohe_fit_found": "ohe_static.fit_transform(merged" in mod_src,
    }

    # ML-01 & ML-02: Austin overlap/censoring + age cliff
    in_df = pd.read_csv(EXTERNAL_DATA_DIR / "austin_animal_center" / "aac_intakes_2013_2025.csv", low_memory=False)
    out_df = pd.read_csv(EXTERNAL_DATA_DIR / "austin_animal_center" / "aac_outcomes_2013_2025.csv", low_memory=False)
    ep_df, _ = _construct_episodes(in_df, out_df)
    dc = ep_df[
        ep_df["animal_type"].isin(["Dog", "Cat"])
        & ep_df["episode_status"].isin(["closed_paired", "right_censored_at_cutoff"])
    ].copy()
    tr = dc[dc["intake_year"] <= 2022]
    te = dc[dc["intake_year"] >= 2023]
    tr_ids = set(tr["animal_id"].astype(str))
    repeat_mask = te["animal_id"].astype(str).isin(tr_ids)
    cens_under_30 = (te["episode_status"] == "right_censored_at_cutoff") & (te["los_days"] < 30.0)
    findings["ML-01"] = {
        "reproduced": int(repeat_mask.sum()) == 814 and int(cens_under_30.sum()) == 451,
        "test_episodes_total": int(len(te)),
        "repeat_animal_episodes_in_test": int(repeat_mask.sum()),
        "repeat_unique_animals_in_test": int(te.loc[repeat_mask, "animal_id"].nunique()),
        "early_censored_under_30d_in_test": int(cens_under_30.sum()),
    }

    intel = IntelligenceService()
    s36 = intel.estimate_adoption_difficulty(species="Dog", age_months=36.0, is_mixed_breed=True, is_stray_intake=True)
    s36_1 = intel.estimate_adoption_difficulty(species="Dog", age_months=36.01, is_mixed_breed=True, is_stray_intake=True)
    findings["ML-02"] = {
        "reproduced": abs(s36_1["adoption_difficulty_score"] - s36["adoption_difficulty_score"]) > 0.05,
        "score_36_0m": s36["adoption_difficulty_score"],
        "score_36_01m": s36_1["adoption_difficulty_score"],
        "jump_at_boundary": round(s36_1["adoption_difficulty_score"] - s36["adoption_difficulty_score"], 4),
    }

    # UX-01: app.js builds #need-animal from state.bootstrap.needs
    js_src = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    findings["UX-01"] = {
        "reproduced": "for (const n of state.bootstrap.needs)" in js_src and "state.bootstrap.animals" not in js_src,
        "populates_need_animal_only_from_existing_needs": "state.bootstrap.animals" not in js_src,
    }

    # PUB-01 & COMP-01
    nb = json.loads((PROJECT_ROOT / "notebooks" / "phase_1_kaggle_reproducible.ipynb").read_text(encoding="utf-8"))
    code_cells = [c for c in nb["cells"] if c.get("cell_type") == "code"]
    findings["PUB-01"] = {
        "reproduced": not (PROJECT_ROOT / "LICENSE").exists() and not (PROJECT_ROOT / "THIRD_PARTY_NOTICES.md").exists(),
        "root_license_exists": (PROJECT_ROOT / "LICENSE").exists(),
        "third_party_notices_exists": (PROJECT_ROOT / "THIRD_PARTY_NOTICES.md").exists(),
    }
    findings["COMP-01"] = {
        "reproduced": len(code_cells) == 2,
        "notebook_code_cell_count": len(code_cells),
    }

    return results


if __name__ == "__main__":
    out = reproduce_all()
    out_path = PROJECT_ROOT / "artifacts" / "public" / "phase2b_before_fix_evidence.json"
    save_json(out_path, out)
    all_repro = all(bool(v.get("reproduced")) for v in out["findings"].values())  # type: ignore[union-attr]
    print(f"Reproduced {len(out['findings'])} findings; all_reproduced={all_repro}")
    for k, v in out["findings"].items():  # type: ignore[union-attr]
        print(f"  {k}: reproduced={v['reproduced']} -> {v}")
