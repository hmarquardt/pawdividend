"""Phase 2C advisory comparator regressions: scope, abstention, separation from welfare."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from pawdividend.advisory import AdoptionOutcomeComparator, advisory_public_metadata
from pawdividend.app import create_app
from pawdividend.config import AUSTIN_ADVISORY_MODEL_PATH
from pawdividend.intelligence import IntelligenceService

INTENT = {"X-Sandbox-Intent": "demo"}


def test_artifact_exists_with_honest_provenance_and_scope():
    import json

    artifact = json.loads(AUSTIN_ADVISORY_MODEL_PATH.read_text())
    assert artifact["schema"] == "pawdividend.advisory.austin_30d.v1"
    assert artifact["provenance"]["evaluation_cohorts_used_for_fitting"] is False
    assert artifact["provenance"]["holdout_2023_2025_used"] is False
    assert artifact["provenance"]["petfinder_weights_used"] is False
    assert artifact["scorer_parity"]["max_abs_difference_vs_lightgbm_raw_score"] < 1e-6
    assert "not_for" in artifact and "funding, matching or reversion allocation" in artifact["not_for"]
    assert any("Malaysian" in item for item in artifact["limitations"])


def test_comparator_scores_and_bands_are_deterministic():
    comparator = AdoptionOutcomeComparator()
    assert comparator.available
    dog = comparator.score(species="Dog", age_months=24.0, is_mixed_breed=True,
                           is_stray_intake=False)
    same = comparator.score(species="Dog", age_months=24.0, is_mixed_breed=True,
                            is_stray_intake=False)
    cat = comparator.score(species="Cat", age_months=24.0, is_mixed_breed=True,
                           is_stray_intake=False)
    assert dog == same
    assert dog["advisory_available"] and not dog["abstained"]
    assert 0.0 <= dog["comparator_probability"] <= 1.0
    assert dog["band"] in {"lower", "typical", "higher"}
    assert dog["evidence_type"] == "derived"
    assert dog["funding_coupling"] == "none"
    assert dog["comparator_probability"] != cat["comparator_probability"]
    assert "probability of adoption" not in dog["band_label"].lower()


def test_comparator_abstains_without_species_or_age():
    comparator = AdoptionOutcomeComparator()
    missing_species = comparator.score(species=None, age_months=12.0, is_mixed_breed=True,
                                       is_stray_intake=True)
    missing_age = comparator.score(species="Dog", age_months=None, is_mixed_breed=True,
                                   is_stray_intake=True)
    for result in (missing_species, missing_age):
        assert result["advisory_available"] is False
        assert result["abstained"] is True
        assert "documented welfare rules" in result["fallback"]
        assert "comparator_probability" not in result


def test_missing_artifact_falls_back_to_rules(tmp_path):
    comparator = AdoptionOutcomeComparator(tmp_path / "absent-model.json")
    assert comparator.available is False
    result = comparator.score(species="Dog", age_months=12.0, is_mixed_breed=True,
                              is_stray_intake=True)
    assert result["advisory_available"] is False
    assert "artifact not found" in result["reason"]
    assert "documented welfare rules" in result["fallback"]


def test_welfare_rules_are_unchanged_and_separate_from_the_comparator():
    rules = IntelligenceService()
    common = {"species": "Dog", "is_mixed_breed": True, "is_stray_intake": True}
    before = rules.score_profile_and_need(age_months=36.0, **common)
    after = rules.score_profile_and_need(age_months=36.01, **common)
    assert before == after
    assert "adoption_difficulty" not in before
    assert "comparator_probability" not in before
    assert "ci_95" not in str(before)
    assert advisory_public_metadata()["funding_coupling"] == "none"


def test_advisory_endpoint_is_workspace_scoped_and_never_moves_money(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/advisory/adoption-comparator", headers=INTENT, json={
            "species": "Dog", "age_months": 24.0,
        }).status_code == 401
        assert c.post("/api/session", headers=INTENT).status_code == 200
        operator = {"X-Demo-User-Id": "usr_operator_1", **INTENT}
        before = c.get("/api/operator/reconcile", headers=operator).json()
        response = c.post("/api/advisory/adoption-comparator", headers=operator, json={
            "species": "Cat", "age_months": 8.0, "is_mixed_breed": False, "is_stray_intake": True,
        })
        assert response.status_code == 200
        payload = response.json()
        assert payload["advisory_available"] is True
        assert payload["funding_coupling"] == "none"
        assert "not_for" in payload
        after = c.get("/api/operator/reconcile", headers=operator).json()
        assert before["reconcile"]["reconciled_exact"] if "reconcile" in before else before["reconciled_exact"]
        assert (before.get("campaigns"), before.get("by_currency")) == (
            after.get("campaigns"), after.get("by_currency")
        )


def test_advisory_endpoint_validates_inputs(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.post("/api/session", headers=INTENT).status_code == 200
        headers = {"X-Demo-User-Id": "usr_rescuer_1", **INTENT}
        invalid = c.post("/api/advisory/adoption-comparator", headers=headers,
                         json={"species": "Rabbit", "age_months": 12})
        assert invalid.status_code == 422
        abstain = c.post("/api/advisory/adoption-comparator", headers=headers, json={})
        assert abstain.status_code == 200 and abstain.json()["abstained"] is True
