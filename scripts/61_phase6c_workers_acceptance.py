#!/usr/bin/env python3
"""Phase 6C — acceptance for the Care Runway Planner, portrait selection, adoption labels.

Runs against a real HTTP target: local `pywrangler dev` (workerd, not the emulator) or the
public production Worker. Compares Worker responses with the local pure-Python scorer for
arithmetic parity, exercises complete / partial / missing-input / horizon-limited cases,
manual budgeting, target acceptance/editing, portrait selection through the Worker
ASSETS architecture, adoption labels and financial safeguards.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pawdividend.advisory import AdoptionOutcomeComparator  # noqa: E402
from pawdividend.care_runway import CareRunwayPlanner  # noqa: E402

INTENT = {"X-Sandbox-Intent": "demo"}
RESCUER = {"X-Demo-User-Id": "usr_rescuer_1", **INTENT}
OPERATOR = {"X-Demo-User-Id": "usr_operator_1", **INTENT}
DONOR = {"X-Demo-User-Id": "usr_donor_2", **INTENT}

PROFILES: dict[str, dict] = {
    "complete": {"species": "Dog", "age_months": 24.0, "is_mixed_breed": True,
                 "is_neutered": True, "intake_type": "Stray", "intake_condition": "Normal",
                 "daily_cost_cents": 2500, "currency": "MYR"},
    "partial_mild": {"species": "Dog", "age_months": 24.0, "is_mixed_breed": True,
                     "is_neutered": None, "intake_type": "Stray", "intake_condition": "Normal",
                     "daily_cost_cents": 2500, "currency": "MYR"},
    "partial_material": {"species": "Dog", "age_months": 24.0, "is_mixed_breed": None,
                         "is_neutered": None, "intake_type": "Stray", "intake_condition": "Normal",
                         "daily_cost_cents": 2500, "currency": "MYR"},
    "missing_inputs": {"species": "Dog", "age_months": None, "is_mixed_breed": None,
                       "is_neutered": None, "intake_type": None, "intake_condition": None,
                       "daily_cost_cents": 2500, "currency": "MYR"},
    "horizon_limited_typical": {"species": "Dog", "age_months": 0.0, "is_mixed_breed": True,
                                "is_neutered": True, "intake_type": "Stray", "intake_condition": "Other",
                                "daily_cost_cents": 2500, "currency": "MYR", "scenario": "typical"},
    "horizon_limited_conservative": {"species": "Dog", "age_months": 0.0, "is_mixed_breed": True,
                                     "is_neutered": True, "intake_type": "Stray", "intake_condition": "Other",
                                     "daily_cost_cents": 2500, "currency": "MYR", "scenario": "conservative"},
    "manual_budget_fallback": {"species": "Dog", "age_months": None, "is_mixed_breed": None,
                               "is_neutered": None, "intake_type": None, "intake_condition": None,
                               "daily_cost_cents": 2500, "currency": "MYR", "manual_care_days": 30},
}


class Recorder:
    def __init__(self) -> None:
        self.checks: list[dict] = []

    def check(self, name: str, ok: bool, detail=None) -> bool:
        self.checks.append({"check": name, "passed": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" — {detail}" if detail is not None and not ok else ""))
        return bool(ok)


def approx(a, b, tol: float = 1e-4) -> bool:
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) <= tol


def parity(client: httpx.Client, rec: Recorder, planner: CareRunwayPlanner, name: str, payload: dict) -> dict:
    local = planner.score(**payload)
    response = client.post("/api/research/care-runway", headers=RESCUER, json=payload)
    remote = response.json() if response.status_code == 200 else {}
    ok = response.status_code == 200 and remote.get("planning_available") is True
    rec.check(f"planner[{name}]: HTTP 200 and planning_available", ok, {"status": response.status_code})
    if not ok:
        return {}
    numeric = (
        [("expected_days", local["expected_days"], remote["expected_days"])]
        + [(f"adoption_{k}", local["adoption_by_day"][k], remote["adoption_by_day"][k]) for k in local["adoption_by_day"]]
        + [(f"{key}_days", local[key], remote[key]) for key in ("p10_days", "p25_days", "median_days", "p75_days", "p80_days", "p90_days")]
        + [("typical_target_cents", local["typical_target_cents"], remote["typical_target_cents"]),
           ("conservative_target_cents", local["conservative_target_cents"], remote["conservative_target_cents"]),
           ("suggested_target_cents", local["suggested_target_cents"], remote["suggested_target_cents"])]
    )
    diffs = [f"{k}:{a}!={b}" for k, a, b in numeric if not approx(a, b)]
    flags = (
        local["input_completeness"] == remote["input_completeness"]
        and local["target_decision"] == remote["target_decision"]
        and local["abstained_from_target"] == remote["abstained_from_target"]
        and local["quantiles"] == remote["quantiles"]
        and local["expected_days_restricted_to_horizon"] == remote["expected_days_restricted_to_horizon"]
    )
    rec.check(f"planner[{name}]: Worker parity with local pure-Python scorer", not diffs and flags,
              {"diffs": diffs, "flags_match": flags})
    return remote


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8787")
    ap.add_argument("--out", default=str(ROOT / "artifacts" / "public" / "phase6c_workers_acceptance.json"))
    ap.add_argument("--expected-commit", default=None)
    args = ap.parse_args()
    base = args.base_url.rstrip("/")
    planner = CareRunwayPlanner()
    comparator = AdoptionOutcomeComparator()
    assert planner.available and comparator.available
    rec = Recorder()
    version: dict = {}
    detail: dict = {}
    started = time.time()

    with httpx.Client(base_url=base, timeout=120.0) as client:
        r = client.get("/api/health")
        health = r.json() if r.status_code == 200 else {}
        rec.check("health: sandbox_simulated_only and live fundraising disabled",
                  r.status_code == 200 and health.get("mode") == "sandbox_simulated_only"
                  and health.get("live_fundraising_enabled") is False, {"status": r.status_code})

        r = client.get("/version.json")
        version = r.json() if r.status_code == 200 else {}
        rec.check("version.json: sandbox_simulated_only", r.status_code == 200
                  and version.get("mode") == "sandbox_simulated_only", version)
        if args.expected_commit:
            rec.check("version.json: deployed commit equals expected",
                      version.get("commit") == args.expected_commit,
                      {"expected": args.expected_commit, "served": version.get("commit")})

        index = client.get("/")
        index_text = index.text if index.status_code == 200 else ""
        rec.check("index: interactive artifact with planner panel (no static-preview marker)",
                  index.status_code == 200 and "care-runway-panel" in index_text
                  and "Manual budgeting alternative" in index_text
                  and "pawdividend-static-preview" not in index_text)
        app_js = client.get("/static/app.js")
        js_text = app_js.text if app_js.status_code == 200 else ""
        rec.check("app.js: currency units, invalidation, manual budgeting and adoption label wiring",
                  app_js.status_code == 200 and all(token in js_text for token in (
                      "adopted_within_30d_probability", "invalidatePlannerIfChanged",
                      "btn-plan-manual-apply", "daily_cost_cents: dailyCostCents",
                      "not reached within 84 days")))
        rec.check("static portrait asset served (Worker ASSETS architecture)",
                  (img := client.get("/static/demo_images/pet_01_bintang.png")).status_code == 200
                  and img.content[:8] == b"\x89PNG\r\n\x1a\n", {"bytes": len(img.content)})

        session = client.post("/api/session", headers=INTENT)
        rec.check("workspace session issued", session.status_code == 200)
        reconcile_before = client.get("/api/operator/reconcile", headers=OPERATOR).json()

        # ---- planner cases + Worker arithmetic parity -----------------------------
        results: dict[str, dict] = {}
        for name, payload in PROFILES.items():
            results[name] = parity(client, rec, planner, name, payload)
        detail["planner"] = results

        complete = results["complete"]
        rec.check("complete profile: recommended target = p80 days x operator daily cost",
                  complete.get("target_decision") == "recommended"
                  and complete.get("suggested_target_cents") == 52500
                  and complete.get("daily_cost_is_operator_supplied") is True
                  and complete.get("expected_days_restricted_to_horizon") is True
                  and complete.get("quantiles", {}).get("p80", {}).get("reached_within_horizon") is True)
        rec.check("complete profile: interpretation notes cover transfer exit and intake-only duration",
                  any("transfer may continue care" in n for n in complete.get("interpretation_notes", []))
                  and any("not remaining care time" in n for n in complete.get("interpretation_notes", [])))
        mild = results["partial_mild"]
        rec.check("partial mild: suggestion kept with non-material sensitivity range",
                  mild.get("target_decision") == "recommended"
                  and mild.get("sensitivity", {}).get("material") is False
                  and mild.get("suggested_target_cents") is not None)
        material = results["partial_material"]
        rec.check("partial material: abstains from model target and requires manual selection",
                  material.get("target_decision") == "manual_required"
                  and material.get("abstained_from_target") is True
                  and material.get("suggested_target_cents") is None
                  and material.get("typical_target_cents") is None
                  and material.get("sensitivity", {}).get("material") is True)
        missing = results["missing_inputs"]
        rec.check("missing inputs: low-information profile abstains from model target",
                  missing.get("input_completeness") == "low_information"
                  and missing.get("target_decision") == "manual_required"
                  and missing.get("suggested_target_cents") is None)
        horizon_t = results["horizon_limited_typical"]
        horizon_c = results["horizon_limited_conservative"]
        rec.check("horizon-limited: unreached p90 is null/not reached, never a day-84 exit",
                  horizon_t.get("quantiles", {}).get("p90", {}) == {"days": None, "reached_within_horizon": False}
                  and horizon_t.get("p90_days") is None
                  and horizon_t.get("conservative_target_cents") is None
                  and horizon_t.get("target_decision") == "recommended")
        rec.check("horizon-limited: conservative scenario abstains with not-reached reason",
                  horizon_c.get("target_decision") == "manual_required"
                  and horizon_c.get("suggested_target_cents") is None
                  and "not reached within the modelled 84-day horizon" in (horizon_c.get("abstention_reason") or ""))
        manual = results["manual_budget_fallback"]
        rec.check("manual budgeting fallback: operator-selected 30 days x 2500 cents = 75000",
                  manual.get("target_decision") == "manual_required"
                  and manual.get("manual_budgeting", {}).get("target_cents") == 75000
                  and manual.get("manual_budgeting", {}).get("operator_selected_days") == 30)

        # ---- target acceptance + editing stored verbatim --------------------------
        def submit_need(title: str, target_cents: int) -> httpx.Response:
            return client.post("/api/rescuer/needs", headers=RESCUER, json={
                "animal_id": None, "organization_id": "org_kl_paws", "need_scope": "shared_shelter",
                "category": "shared_facility", "title": title, "target_cents": target_cents,
                "currency": "MYR", "urgency_tier": "medium", "has_supporting_doc": True,
                "supporting_doc_ref": "SIM-PHASE6C.pdf",
            })

        accepted = submit_need("Phase 6C accepted manual budget", int(manual["manual_budgeting"]["target_cents"]))
        accepted_need = (accepted.json().get("need") or {}) if accepted.status_code == 200 else {}
        rec.check("accept suggested/manual target: need stores 75000 cents verbatim",
                  accepted.status_code == 200 and accepted_need.get("target_cents") == 75000
                  and accepted_need.get("eligibility_status") == "pending_review")
        edited = submit_need("Phase 6C edited operator target", 90000)
        edited_need = (edited.json().get("need") or {}) if edited.status_code == 200 else {}
        rec.check("edit target: need stores edited 90000 cents verbatim",
                  edited.status_code == 200 and edited_need.get("target_cents") == 90000)
        accepted2 = submit_need("Phase 6C suggested target from model", int(complete["suggested_target_cents"]))
        rec.check("accept model suggested target: need stores 52500 cents verbatim",
                  accepted2.status_code == 200 and (accepted2.json().get("need") or {}).get("target_cents") == 52500)

        # ---- portrait selection via Worker deployment architecture ----------------
        animal_response = client.post("/api/rescuer/animals", headers=RESCUER, json={
            "organization_id": "org_kl_paws", "fictional_name": "Bintang Phase 6C (Fictional)",
            "species": "Dog", "age_months": 24, "bio_summary": "Fictional rescue dog for Phase 6C portrait acceptance.",
            "image_filename": "pet_01_bintang.png", "state_region": "Penang",
        })
        animal_body = animal_response.json() if animal_response.status_code == 200 else {}
        animal = animal_body.get("animal") or {}
        rec.check("portrait selection: bundled synthetic portrait accepted on this runtime",
                  animal_response.status_code == 200 and animal.get("image_filename") == "pet_01_bintang.png"
                  and (animal.get("intelligence") or {}).get("photo_quality", {}).get("has_photo") is True,
                  {"status": animal_response.status_code, "detail": animal_response.text[:200]})
        bad_portrait = client.post("/api/rescuer/animals", headers=RESCUER, json={
            "organization_id": "org_kl_paws", "fictional_name": "Bad Portrait Phase 6C",
            "species": "Dog", "age_months": 24, "bio_summary": "Fictional rescue dog with invalid portrait.",
            "image_filename": "../secrets.png", "state_region": "Penang",
        })
        rec.check("portrait selection: invalid filename rejected (400)", bad_portrait.status_code == 400)

        # ---- corrected adoption probability label ---------------------------------
        advisory_response = client.post("/api/advisory/adoption-comparator", headers=RESCUER, json={
            "species": "Dog", "age_months": 30.0, "is_mixed_breed": True, "is_stray_intake": False,
        })
        advisory = advisory_response.json() if advisory_response.status_code == 200 else {}
        local_advisory = comparator.score(species="Dog", age_months=30.0, is_mixed_breed=True, is_stray_intake=False)
        rec.check("adoption label: exposed complement equals 1 - P(no adoption), band says non-adoption",
                  advisory_response.status_code == 200 and advisory.get("advisory_available") is True
                  and approx(advisory.get("adopted_within_30d_probability"),
                             1.0 - float(advisory.get("comparator_probability", -1)), 1e-4)
                  and "non-adoption" in (advisory.get("band_label") or "").lower()
                  and "adopted_within_30d_probability" in (advisory.get("probability_semantics") or "")
                  and approx(advisory.get("comparator_probability"), local_advisory["comparator_probability"]))
        animal_advisory = animal_body.get("advisory_comparator") or {}
        rec.check("adoption label: intake response carries explicit adoption probability",
                  approx(animal_advisory.get("adopted_within_30d_probability"),
                         1.0 - float(animal_advisory.get("comparator_probability", -1)), 1e-4))

        # ---- planner writes nothing; safeguards unchanged -------------------------
        reconcile_after = client.get("/api/operator/reconcile", headers=OPERATOR).json()
        rec.check("planner writes nothing: reconciliation identical before/after planner calls",
                  reconcile_before.get("by_currency") == reconcile_after.get("by_currency")
                  and reconcile_before.get("campaigns") == reconcile_after.get("campaigns"),
                  {"before": bool(reconcile_before.get("reconciled_exact")), "after": reconcile_after.get("reconciled_exact")})
        rec.check("reconciliation PASS on this workspace", reconcile_after.get("reconciled_exact") is True
                  and reconcile_after.get("invariant_zero_overspend") is True)

        cross = client.post("/api/donor/contribute", headers=DONOR, json={
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "USD",
            "donor_amount_cents": 500, "idempotency_key": f"phase6c-cross-{int(started)}",
            "payment_outcome": "settled",
        })
        rec.check("currency isolation: cross-currency gift rejected", cross.status_code == 409,
                  {"status": cross.status_code, "detail": cross.text[:160]})
        live = client.post("/api/donor/contribute", headers=DONOR, json={
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
            "donor_amount_cents": 500, "idempotency_key": f"phase6c-live-{int(started)}",
            "payment_outcome": "live",
        })
        rec.check("live payment outcome refused (422)", live.status_code == 422)
        failed = client.post("/api/donor/contribute", headers=DONOR, json={
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
            "donor_amount_cents": 500, "idempotency_key": f"phase6c-failed-{int(started)}",
            "payment_outcome": "failed",
        })
        failed_body = failed.json() if failed.status_code == 200 else {}
        rec.check("failed payment issues no receipt and no match", failed.status_code == 200
                  and failed_body.get("receipt") is None
                  and (failed_body.get("contribution") or {}).get("matched_cents") == 0)
        tax = client.post("/api/operator/organizations/org_kl_paws/verify", headers=OPERATOR, json={
            "status": "verified", "evidence_note": "Phase 6C official tax receipt prohibition check",
            "enable_official_tax_receipts": True,
        })
        rec.check("official tax receipt toggle refused (400)", tax.status_code == 400)

        # ---- workspace isolation ------------------------------------------------
        with httpx.Client(base_url=base, timeout=120.0) as other:
            other_session = other.post("/api/session", headers=INTENT)
            other_boot = other.get("/api/bootstrap", headers=RESCUER).json() if other_session.status_code == 200 else {}
            other_titles = {n.get("title") for n in other_boot.get("needs", [])}
            rec.check("workspace isolation: needs created in workspace A are absent in workspace B",
                      other_session.status_code == 200 and other_session.cookies != client.cookies
                      and "Phase 6C accepted manual budget" not in other_titles
                      and "Phase 6C edited operator target" not in other_titles,
                      {"other_needs": len(other_boot.get("needs", []))})

    passed = sum(1 for c in rec.checks if c["passed"])
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "phase": "6C",
        "base_url": base,
        "version": version,
        "expected_commit": args.expected_commit,
        "checks_passed": passed,
        "checks_total": len(rec.checks),
        "checks": rec.checks,
        "planner_cases": detail.get("planner", {}),
        "runtime_seconds": round(time.time() - started, 2),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print(f"{passed}/{len(rec.checks)} checks passed -> {out}")
    return 0 if passed == len(rec.checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
