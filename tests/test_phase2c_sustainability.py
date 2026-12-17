"""Phase 2C sustainability model: hypothetical labelling, separation, arithmetic."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from pawdividend.app import create_app
from pawdividend.sustainability import sustainability_model

INTENT = {"X-Sandbox-Intent": "demo"}


def test_model_is_labelled_hypothetical_and_excludes_charitable_funds():
    model = sustainability_model()
    assert model["evidence_type"] == "hypothetical"
    assert model["assumptions"]["measured_donations"] == 0
    assert model["assumptions"]["measured_sponsors"] == 0
    assert model["assumptions"]["validated_willingness_to_pay"] is False
    assert "excluded from platform operating revenue" in model["boundary"]
    assert model["unresolved"]


def test_cost_scenarios_match_the_phase1_matrix():
    costs = sustainability_model()["cost_scenarios"]
    assert costs["expected"]["standalone_cost_usd"] == 137.03
    assert costs["expected"]["integrated_cost_usd"] == 84.97
    assert costs["expected"]["hypothetical_sponsor_match_usd"] == 360.0
    assert costs["conservative"]["standalone_cost_usd"] == 255.33
    assert costs["favorable"]["integrated_cost_usd"] == 68.46


def test_grid_and_break_even_arithmetic_is_consistent():
    model = sustainability_model()
    assert len(model["support_grid"]) == 108
    for row in model["break_even"]:
        assert row["monthly_cost_usd"] > 0
        assert row["platform_sponsors_at_50_usd_needed_beyond_5pct_allowance"] >= 0
        assert row["admin_allowance_pct_needed_beyond_5pct_floor"] >= 0
    expected_standalone = next(
        r for r in model["break_even"] if r["scenario"] == "expected" and r["mode"] == "standalone"
    )
    assert expected_standalone["platform_sponsors_at_50_usd_needed_beyond_5pct_allowance"] == 3
    # 5% of 360 = 18; (137.03 - 18) / 360 = 33.06%
    assert round(expected_standalone["admin_allowance_pct_needed_beyond_5pct_floor"], 1) == 33.1


def test_donor_conversion_rows_are_context_only():
    rows = sustainability_model()["donor_conversion_context"]
    assert rows and all("do not pay for platform operations" in r["note"] for r in rows)


def test_sustainability_endpoint_requires_a_workspace(tmp_path: Path):
    app = create_app(tmp_path / "seed.db")
    with TestClient(app) as c:
        assert c.get("/api/research/sustainability", headers=INTENT).status_code == 401
        assert c.post("/api/session", headers=INTENT).status_code == 200
        payload = c.get("/api/research/sustainability", headers=INTENT).json()
    assert payload["simulated_only"] is True
    assert payload["evidence_type"] == "hypothetical"
