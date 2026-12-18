"""Phase 6B: care-runway planner, release artifact, defect fixes and UI wiring."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

from fastapi.testclient import TestClient

import pawdividend.app as app_module
from pawdividend.app import bundled_portrait_allowlist, create_app
from pawdividend.care_runway import (
    CARE_RUNWAY_SCHEMA,
    FEATURE_ORDER,
    CareRunwayPlanner,
    care_runway_public_metadata,
)
from pawdividend.config import (
    BUNDLED_DEMO_PORTRAITS,
    CARE_RUNWAY_MODEL_PATH,
    DEMO_IMAGES_DIR,
    PROJECT_ROOT,
)
from pawdividend.intelligence import IntelligenceService

INTENT = {"X-Sandbox-Intent": "demo"}
OPERATOR = {"X-Demo-User-Id": "usr_operator_1", **INTENT}
RESCUER = {"X-Demo-User-Id": "usr_rescuer_1", **INTENT}

PLAN_INPUT = {
    "species": "Dog", "age_months": 30.0, "is_mixed_breed": True, "is_neutered": True,
    "intake_type": "Stray", "intake_condition": "Normal",
    "daily_cost_cents": 2500, "currency": "MYR",
}

PARTIAL_MATERIAL_INPUT = {
    "species": "Dog", "age_months": 24.0, "is_mixed_breed": None, "is_neutered": None,
    "intake_type": "Stray", "intake_condition": "Normal",
    "daily_cost_cents": 2500, "currency": "MYR",
}

PARTIAL_MILD_INPUT = {
    "species": "Dog", "age_months": 24.0, "is_mixed_breed": True, "is_neutered": None,
    "intake_type": "Stray", "intake_condition": "Normal",
    "daily_cost_cents": 2500, "currency": "MYR",
}

LOW_INFORMATION_INPUT = {
    "species": "Dog", "age_months": None, "is_mixed_breed": None, "is_neutered": None,
    "intake_type": None, "intake_condition": None,
    "daily_cost_cents": 2500, "currency": "MYR",
}


def test_release_artifact_provenance_and_release_requirements():
    artifact = json.loads(CARE_RUNWAY_MODEL_PATH.read_text())
    assert artifact["schema"] == CARE_RUNWAY_SCHEMA
    assert tuple(artifact["feature_order"]) == FEATURE_ORDER
    assert artifact["training_shelters"] == ["austin", "long_beach", "louisville"]
    assert artifact["external_domains_used_for_training"] is False
    assert artifact["petfinder_weights_used"] is False
    assert artifact["restricted_data_used"] is False
    assert artifact["provenance"]["external_domains_previously_examined"] is True
    assert artifact["provenance"]["evaluation_cohorts_used_for_fitting"] is False
    assert artifact["provenance"]["austin_2023_2025_holdout_used"] is False
    assert artifact["provenance"]["contains_row_level_data"] is False
    assert artifact["scorer_parity"]["passed"] is True
    assert artifact["scorer_parity"]["max_abs_probability_difference"] < 1e-6
    assert CARE_RUNWAY_MODEL_PATH.stat().st_size < 1_500_000
    assert artifact["planning"]["operator_override_allowed"] is True
    assert any("not a guarantee" in item for item in artifact["limitations"])
    assert any("Malaysian" in item for item in artifact["limitations"])
    assert artifact["hyperparameters"]["shelter_weighting"] == "equal total weight per shelter"


def test_planner_scores_deterministically_with_target_semantics():
    planner = CareRunwayPlanner()
    assert planner.available
    kwargs = dict(PLAN_INPUT, manual_care_days=30)
    first = planner.score(**kwargs)
    second = planner.score(**kwargs)
    assert first == second
    assert first["planning_available"] and not first["abstained"]
    assert first["planning_estimate"] is True and first["evidence_type"] == "estimated"
    assert first["funding_coupling"] == "none"
    assert first["operator_override_allowed"] is True
    assert first["target_is_suggestion_only"] is True
    assert first["input_completeness"] == "complete"
    assert first["target_decision"] == "recommended"
    assert first["abstained_from_target"] is False
    assert first["sensitivity"] is None
    adoption = first["adoption_by_day"]
    assert 0.0 <= adoption["day_7"] <= adoption["day_28"] <= adoption["day_56"] <= adoption["day_84"] <= 1.0
    assert (first["p10_days"] <= first["p25_days"] <= first["median_days"] <= first["p75_days"]
            <= first["p80_days"] <= first["p90_days"] <= 84)
    assert 0.0 < first["expected_days"] <= 84.0
    assert first["expected_days_restricted_to_horizon"] is True
    assert first["expected_days_horizon_days"] == 84
    assert "84-day horizon" in first["expected_days_note"] and "right-censored" in first["expected_days_note"]
    for key in ("p50", "p80", "p90"):
        assert first["quantiles"][key]["reached_within_horizon"] is True
    assert first["suggested_target_cents"] == max(100, round(first["p80_days"] * 2500 / 100) * 100)
    assert first["daily_cost_is_operator_supplied"] is True
    assert first["manual_budgeting"]["operator_selected_days"] == 30
    assert first["manual_budgeting"]["target_cents"] == 30 * 2500
    conservative = planner.score(**{**kwargs, "scenario": "conservative"})
    assert conservative["suggested_target_cents"] == max(
        100, round(conservative["p90_days"] * 2500 / 100) * 100)
    assert conservative["suggested_target_cents"] >= first["suggested_target_cents"]
    assert "central 80% interval" in first["probability_semantics"]
    assert "80th-percentile fundraising buffer is a different statistic" in first["probability_semantics"]
    assert any("transfer may continue care" in note for note in first["interpretation_notes"])
    assert any("not remaining care time" in note for note in first["interpretation_notes"])
    assert care_runway_public_metadata()["funding_coupling"] == "none"


def test_planner_abstains_without_species_or_artifact(tmp_path: Path):
    planner = CareRunwayPlanner()
    missing = planner.score(species=None, age_months=12.0, is_mixed_breed=None, is_neutered=None,
                            intake_type=None, intake_condition=None,
                            daily_cost_cents=2000, currency="MYR")
    assert missing["planning_available"] is False and missing["abstained"] is True
    assert "Documented welfare rules" in missing["fallback"]
    assert "suggested_target_cents" not in missing
    absent = CareRunwayPlanner(tmp_path / "absent.json")
    assert absent.available is False
    result = absent.score(**PLAN_INPUT)
    assert result["planning_available"] is False and "artifact not found" in result["reason"]


def test_planner_falls_back_to_bundled_worker_module(monkeypatch, tmp_path: Path):
    model_json = CARE_RUNWAY_MODEL_PATH.read_text()
    monkeypatch.setitem(sys.modules, "care_runway_artifact",
                        types.SimpleNamespace(CARE_RUNWAY_MODEL_JSON=model_json))
    planner = CareRunwayPlanner(artifact_path=tmp_path / "missing.json")
    assert planner.available is True
    scored = planner.score(**PLAN_INPUT)
    assert scored["planning_available"] is True


def test_care_runway_endpoint_requires_session_and_validates(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/research/care-runway", headers=INTENT, json=PLAN_INPUT).status_code == 401
        assert c.post("/api/session", headers=INTENT).status_code == 200
        assert c.post("/api/research/care-runway", headers=RESCUER,
                      json={**PLAN_INPUT, "species": "Rabbit"}).status_code == 422
        assert c.post("/api/research/care-runway", headers=RESCUER,
                      json={**PLAN_INPUT, "daily_cost_cents": 0}).status_code == 422
        assert c.post("/api/research/care-runway", headers=RESCUER,
                      json={**PLAN_INPUT, "scenario": "wishful"}).status_code == 422
        ok = c.post("/api/research/care-runway", headers=RESCUER,
                    json={**PLAN_INPUT, "scenario": "conservative"})
        assert ok.status_code == 200
        body = ok.json()
        assert body["simulated_only"] is True
        assert body["planning_available"] is True
        assert body["scenario"] == "conservative"
        assert body["funding_coupling"] == "none"
        assert body["evidence_type"] == "estimated"


def test_care_runway_planner_moves_no_money_and_stays_separate_from_welfare(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        before = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        plan = c.post("/api/research/care-runway", headers=RESCUER,
                      json={**PLAN_INPUT, "species": "Cat", "age_months": 8}).json()
        assert plan["planning_available"] is True
        after = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        assert before["reconciled_exact"] is True and after["reconciled_exact"] is True
        assert before["invariant_zero_overspend"] is True and after["invariant_zero_overspend"] is True
        assert (before.get("campaigns"), before.get("by_currency")) == (
            after.get("campaigns"), after.get("by_currency"))
    rules = IntelligenceService().evaluate_documented_welfare_need(
        expense_category="medical_treatment", target_cents=25_000,
        urgency_tier="medium", has_supporting_doc=True,
    )
    assert "suggested_target_cents" not in rules
    assert "adoption" not in json.dumps(rules).lower()


def test_planning_suggestion_is_operator_editable_and_never_overwrites_need_target(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        plan = c.post("/api/research/care-runway", headers=RESCUER,
                      json={**PLAN_INPUT, "daily_cost_cents": 2500}).json()
        # The operator picks a different amount on purpose: submission must store it verbatim.
        chosen = int(plan["suggested_target_cents"]) + 12_300
        submitted = c.post("/api/rescuer/needs", headers=RESCUER, json={
            "animal_id": None, "organization_id": "org_kl_paws", "need_scope": "shared_shelter",
            "category": "shared_facility", "title": "Planner override target test",
            "target_cents": chosen, "currency": "MYR", "urgency_tier": "medium",
            "has_supporting_doc": True, "supporting_doc_ref": "SIM-PLAN-TEST.pdf",
        })
        assert submitted.status_code == 200, submitted.text
        assert submitted.json()["need"]["target_cents"] == chosen
        assert submitted.json()["need"]["eligibility_status"] == "pending_review"


def test_static_portrait_allowlist_matches_bundled_portraits():
    on_disk = {p.name for p in DEMO_IMAGES_DIR.glob("pet_*.png")}
    assert set(BUNDLED_DEMO_PORTRAITS) == on_disk
    assert len(BUNDLED_DEMO_PORTRAITS) == 16
    assert set(bundled_portrait_allowlist()) == on_disk


def test_portrait_selection_works_without_filesystem_like_worker(monkeypatch, tmp_path: Path):
    # Simulate Cloudflare Workers: static assets come from the ASSETS binding, so the local
    # demo_images directory does not exist for Python; portrait validation must still work.
    absent_dir = tmp_path / "no-such-demo-images"
    monkeypatch.setattr(app_module, "ALLOWED_IMAGES", bundled_portrait_allowlist(absent_dir))
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        response = c.post("/api/rescuer/animals", headers=RESCUER, json={
            "organization_id": "org_kl_paws", "fictional_name": "Bintang Worker Test",
            "species": "Dog", "age_months": 24, "bio_summary": "Fictional rescue dog in worker portrait test.",
            "image_filename": "pet_01_bintang.png", "state_region": "Penang",
        })
        assert response.status_code == 200, response.text
        animal = response.json()["animal"]
        assert animal["image_filename"] == "pet_01_bintang.png"
        assert animal["intelligence"]["photo_quality"]["has_photo"] is True
        bad = c.post("/api/rescuer/animals", headers=RESCUER, json={
            "organization_id": "org_kl_paws", "fictional_name": "Bad Portrait Test",
            "species": "Dog", "age_months": 24, "bio_summary": "Fictional rescue dog with invalid portrait.",
            "image_filename": "../secrets.png", "state_region": "Penang",
        })
        assert bad.status_code == 400


def test_static_ui_wires_care_runway_planner_and_correct_adoption_probability():
    app_js = (PROJECT_ROOT / "src" / "pawdividend/static/app.js").read_text()
    index_html = (PROJECT_ROOT / "src" / "pawdividend/static/index.html").read_text()
    assert "/api/research/care-runway" in app_js
    assert "adopted_within_30d_probability" in app_js
    for ident in ("care-runway-panel", "btn-plan-runway", "plan-output", "plan-species",
                  "plan-age", "plan-intake", "plan-condition", "plan-mixed",
                  "plan-neutered", "plan-daily-cost", "plan-scenario", "plan-currency",
                  "plan-stale-note", "manual-budget-panel", "plan-manual-days",
                  "plan-manual-formula", "btn-plan-manual-apply", "care-runway-method-card"):
        assert ident in index_html, ident
    for ident in ("btn-plan-runway", "plan-output", "plan-species", "plan-age",
                  "plan-intake", "plan-condition", "plan-mixed", "plan-neutered",
                  "plan-daily-cost", "plan-scenario", "plan-currency", "plan-stale-note",
                  "plan-manual-days", "plan-manual-formula", "btn-plan-manual-apply"):
        assert ident in app_js, ident
    assert "not a Malaysian prediction" in index_html
    assert "not a guarantee of fundraising coverage" in index_html
    assert "edit or ignore" in index_html
    # Currency-unit UI with integer-cent accounting internally; no integer cents in the input.
    assert "value=\"25.00\"" in index_html
    assert "Math.round(value * 100)" in app_js
    assert "daily_cost_cents: dailyCostCents" in app_js
    # Stale recommendation invalidation and manual budgeting are wired.
    assert "invalidatePlannerIfChanged" in app_js
    assert "plan-stale-note" in app_js
    assert "updateManualBudget" in app_js
    assert "btn-plan-manual-apply" in app_js
    assert "not reached within 84 days" in app_js
    assert "expected_days_horizon_days" in app_js
    # The planner target is applied only through an explicit button click in the browser.
    assert "Use suggested target" in app_js


def test_integration_manifest_exposes_care_runway_capability(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        manifest = c.get("/api/integration/v1/manifest").json()
    assert "care_runway_planner" in manifest["capabilities"]
    assert manifest["endpoints"]["care_runway_planner"] == "/api/research/care-runway"
    assert manifest["care_runway"]["funding_coupling"] == "none"
    assert manifest["care_runway"]["operator_override"] is True
    assert manifest["care_runway"]["available"] is True


def test_worker_staging_bundles_care_runway_artifact():
    staging = (PROJECT_ROOT / "scripts/41_stage_cloudflare_worker.py").read_text()
    assert "care_runway_artifact.py" in staging
    assert "CARE_RUNWAY_MODEL_JSON" in staging
    manifest_builder = (PROJECT_ROOT / "scripts/30_build_release_artifact.py").read_text()
    assert '"care_runway"' in manifest_builder
    assert "CARE_RUNWAY_MODEL_PATH" in manifest_builder


def test_low_information_abstains_from_target_and_offers_manual_budgeting():
    planner = CareRunwayPlanner()
    result = planner.score(**LOW_INFORMATION_INPUT, manual_care_days=30)
    assert result["input_completeness"] == "low_information"
    assert result["target_decision"] == "manual_required"
    assert result["abstained_from_target"] is True
    assert "Low-information profile" in result["abstention_reason"]
    assert result["suggested_target_cents"] is None
    assert result["typical_target_cents"] is None
    assert result["conservative_target_cents"] is None
    assert result["suggested_days"] is None
    assert result["manual_budgeting"]["target_cents"] == 30 * 2500
    assert result["manual_budgeting"]["operator_selected_days"] == 30
    assert "No model estimate is used" in result["manual_budgeting"]["description"]
    assert "suggested_target_cents" not in result or result["suggested_target_cents"] is None


def test_partial_material_sensitivity_requires_manual_target():
    planner = CareRunwayPlanner()
    result = planner.score(**PARTIAL_MATERIAL_INPUT)
    assert result["input_completeness"] == "partial"
    assert result["target_decision"] == "manual_required"
    assert result["abstained_from_target"] is True
    assert "Sensitivity to missing inputs is material" in result["abstention_reason"]
    assert result["suggested_target_cents"] is None
    assert result["typical_target_cents"] is None
    assert result["conservative_target_cents"] is None
    sensitivity = result["sensitivity"]
    assert sensitivity["material"] is True
    assert sensitivity["missing_inputs"] == ["is_mixed_breed", "is_neutered"]
    assert sensitivity["typical_target_cents"]["min"] == sensitivity["typical_target_cents"]["max"]
    assert sensitivity["conservative_target_cents"]["relative_span"] > sensitivity["relative_span_threshold"]
    assert "not an imputation" in sensitivity["method"]
    # Unknown inputs remain unknown in the echo of inputs used.
    assert result["inputs_used"]["is_mixed_breed"] is None
    assert result["inputs_used"]["is_neutered"] is None


def test_partial_non_material_sensitivity_keeps_suggestion_with_range():
    planner = CareRunwayPlanner()
    result = planner.score(**PARTIAL_MILD_INPUT)
    assert result["input_completeness"] == "partial"
    assert result["target_decision"] == "recommended"
    assert result["abstained_from_target"] is False
    assert result["sensitivity"]["material"] is False
    assert result["sensitivity"]["missing_inputs"] == ["is_neutered"]
    assert result["suggested_target_cents"] is not None
    assert result["typical_target_cents"] is not None
    assert result["conservative_target_cents"] is not None


def test_unreached_quantile_is_not_reported_as_day_84_exit():
    from pawdividend.care_runway import _quantile_days
    assert _quantile_days([0.1, 0.2], 0.9) == (None, False)
    assert _quantile_days([0.5, 0.91], 0.9) == (14, True)
    planner = CareRunwayPlanner()
    # Complete profile whose cumulative exit at 84 days stays below 90%.
    unreached = planner.score(species="Dog", age_months=0.0, is_mixed_breed=True,
                              is_neutered=True, intake_type="Stray", intake_condition="Other",
                              daily_cost_cents=2500, currency="MYR", scenario="typical")
    assert unreached["quantiles"]["p90"]["reached_within_horizon"] is False
    assert unreached["quantiles"]["p90"]["days"] is None
    assert unreached["p90_days"] is None
    assert unreached["typical_target_cents"] is not None  # typical scenario still reached
    assert unreached["conservative_target_cents"] is None  # unreached p90 is never a numeric day-84 target
    conservative = planner.score(species="Dog", age_months=0.0, is_mixed_breed=True,
                                 is_neutered=True, intake_type="Stray", intake_condition="Other",
                                 daily_cost_cents=2500, currency="MYR", scenario="conservative")
    assert conservative["target_decision"] == "manual_required"
    assert conservative["suggested_target_cents"] is None
    assert conservative["conservative_target_cents"] is None
    assert "not reached within the modelled 84-day horizon" in conservative["abstention_reason"]
    assert conservative["quantiles"]["p90"]["days"] is None


def test_endpoint_manual_budgeting_and_validation(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        ok = c.post("/api/research/care-runway", headers=RESCUER,
                    json={**LOW_INFORMATION_INPUT, "manual_care_days": 30})
        assert ok.status_code == 200
        body = ok.json()
        assert body["target_decision"] == "manual_required"
        assert body["suggested_target_cents"] is None
        assert body["manual_budgeting"]["target_cents"] == 75_000
        bad_days = c.post("/api/research/care-runway", headers=RESCUER,
                          json={**PLAN_INPUT, "manual_care_days": 0})
        assert bad_days.status_code == 422
        recommended = c.post("/api/research/care-runway", headers=RESCUER, json=PLAN_INPUT).json()
        assert recommended["target_decision"] == "recommended"
        assert recommended["suggested_target_cents"] == 35_000
