"""Transparent operating-sustainability sensitivity model (hypothetical inputs only).

Every monetary input here is a modelling assumption or a label taken from the
Phase 1/2B cost matrix. Nothing in this module is a measured donation, sponsor,
partnership or validated willingness to pay. Charitable gifts are shown only as
context: restricted charitable funds are never operating revenue.
"""

from __future__ import annotations

import math
from typing import Any

from pawdividend.economics import compute_economics_matrix

EVIDENCE_TYPE = "hypothetical"
SPONSOR_PLATFORM_FEE_USD = 50.0  # illustrative monthly sponsor subscription
CHARITY_SOFTWARE_FEE_USD = 40.0  # illustrative monthly fee from a charity's own funds
ADMIN_ALLOWANCE_GRID = (0.05, 0.10, 0.15)
PLATFORM_SPONSOR_GRID = (0, 1, 3, 6)
CHARITY_GRID = (0, 1, 2)
DONOR_CONVERSION_GRID = (0.005, 0.01, 0.02, 0.03, 0.045)

BOUNDARY = (
    "Restricted charitable gifts, sponsor match pools and any reversion grants are "
    "excluded from platform operating revenue. An illustrative sponsor administration "
    "allowance is the only modelled link between a campaign and software operations."
)


def _tier_costs() -> dict[str, dict[str, float]]:
    matrix = compute_economics_matrix()["scenarios"]
    out: dict[str, dict[str, float]] = {}
    for scenario, tiers in matrix.items():
        tier = tiers[0]
        costs = tier["organizational_costs_usd"]
        processing = float(tier["payment_processing_usd"])
        workload = tier["workload"]
        out[scenario] = {
            "standalone_cost_usd": round(5 + 3 + processing + costs["subtotal_non_technical"], 2),
            "integrated_cost_usd": round(
                2 + 1 + processing + 0.5 * costs["rescuer_verification"]
                + costs["sponsor_acquisition"] + 0.5 * costs["support_and_moderation"]
                + 0.5 * costs["maintenance_engineering"], 2
            ),
            "hypothetical_gross_gifts_usd": float(workload["hypothetical_gross_donor_usd"]),
            "hypothetical_sponsor_match_usd": float(workload["hypothetical_sponsor_match_usd"]),
            "payment_processing_usd": processing,
            "labor_and_operations_usd": round(costs["subtotal_non_technical"], 2),
        }
    return out


def sustainability_model() -> dict[str, Any]:
    """Return the cost grid, support grid, break-even conditions and boundary notes."""
    costs = _tier_costs()
    grid: list[dict[str, Any]] = []
    for scenario, row in costs.items():
        for allowance_pct in ADMIN_ALLOWANCE_GRID:
            for sponsors in PLATFORM_SPONSOR_GRID:
                for charities in CHARITY_GRID:
                    operating_support = (
                        row["hypothetical_sponsor_match_usd"] * allowance_pct
                        + sponsors * SPONSOR_PLATFORM_FEE_USD
                        + charities * CHARITY_SOFTWARE_FEE_USD
                    )
                    grid.append({
                        "scenario": scenario,
                        "admin_allowance_pct": allowance_pct,
                        "platform_sponsors_at_50_usd": sponsors,
                        "participating_charities_at_40_usd": charities,
                        "monthly_operating_support_usd": round(operating_support, 2),
                        "standalone_gap_usd": round(row["standalone_cost_usd"] - operating_support, 2),
                        "integrated_gap_usd": round(row["integrated_cost_usd"] - operating_support, 2),
                    })

    break_even: list[dict[str, Any]] = []
    floor_support = costs["expected"]["hypothetical_sponsor_match_usd"] * 0.05
    max_support = (
        costs["expected"]["hypothetical_sponsor_match_usd"] * max(ADMIN_ALLOWANCE_GRID)
        + max(PLATFORM_SPONSOR_GRID) * SPONSOR_PLATFORM_FEE_USD
        + max(CHARITY_GRID) * CHARITY_SOFTWARE_FEE_USD
    )
    for scenario, row in costs.items():
        match = max(1.0, row["hypothetical_sponsor_match_usd"])
        for mode, key in (("standalone", "standalone_cost_usd"), ("integrated", "integrated_cost_usd")):
            cost = row[key]
            residual = max(0.0, cost - match * 0.05)
            break_even.append({
                "scenario": scenario,
                "mode": mode,
                "monthly_cost_usd": cost,
                "admin_allowance_pct_needed_beyond_5pct_floor": round(residual / match * 100, 1),
                "platform_sponsors_at_50_usd_needed_beyond_5pct_allowance": int(
                    math.ceil(residual / SPONSOR_PLATFORM_FEE_USD)
                ),
                "participating_charities_at_40_usd_needed_beyond_5pct_allowance": int(
                    math.ceil(residual / CHARITY_SOFTWARE_FEE_USD)
                ),
                "covered_by_max_grid": bool(max_support >= cost),
            })

    conversion: list[dict[str, Any]] = []
    for scenario, row in costs.items():
        for pct in DONOR_CONVERSION_GRID:
            conversion.append({
                "scenario": scenario,
                "donor_conversion_pct_of_1000_mau": pct,
                "hypothetical_monthly_gifts": int(round(1000 * pct)),
                "hypothetical_gross_gifts_usd": round(1000 * pct * 24.0, 2),
                "note": "Context only: charitable gifts do not pay for platform operations.",
            })

    return {
        "evidence_type": EVIDENCE_TYPE,
        "simulated_only": True,
        "assumptions": {
            "mau": 1000,
            "sponsor_platform_fee_usd_per_month": SPONSOR_PLATFORM_FEE_USD,
            "charity_software_fee_usd_per_month": CHARITY_SOFTWARE_FEE_USD,
            "admin_allowance_pct_grid": list(ADMIN_ALLOWANCE_GRID),
            "platform_sponsor_count_grid": list(PLATFORM_SPONSOR_GRID),
            "participating_charity_count_grid": list(CHARITY_GRID),
            "donor_conversion_grid": list(DONOR_CONVERSION_GRID),
            "avg_gift_usd_context": 24.0,
            "expected_scenario_floor_support_usd": round(floor_support, 2),
            "expected_scenario_max_grid_support_usd": round(max_support, 2),
            "measured_donations": 0,
            "measured_sponsors": 0,
            "validated_willingness_to_pay": False,
        },
        "boundary": BOUNDARY,
        "cost_scenarios": costs,
        "support_grid": grid,
        "break_even": break_even,
        "donor_conversion_context": conversion,
        "unresolved": [
            "No sponsor, charity or donor has agreed to any fee or allowance.",
            "Charity software fees must come from the charity's own unrestricted funds, never restricted donations.",
            "Platform staffing hours remain the largest cost and are unnegotiated.",
            "Regulatory sign-off for any allowance or software fee is not established.",
        ],
    }

