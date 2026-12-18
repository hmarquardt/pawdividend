#!/usr/bin/env python3
"""Phase 6B — representative Care Runway Planner outputs from the deployed artifact.

Uses the pure-Python scorer only (no paid API). Daily care cost is operator-supplied and
illustrative (RM 25/day = 2,500 cents); it is not Malaysian cost evidence.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pawdividend.care_runway import CareRunwayPlanner

OUT = ROOT / "artifacts" / "public" / "phase6b_planner_examples.json"
DAILY_COST_CENTS = 2500

PROFILES = [
    ("young_adult_dog", {"species": "Dog", "age_months": 30.0, "is_mixed_breed": True,
                         "is_neutered": True, "intake_type": "Stray", "intake_condition": "Normal"}),
    ("juvenile_cat", {"species": "Cat", "age_months": 8.0, "is_mixed_breed": True,
                      "is_neutered": True, "intake_type": "Stray", "intake_condition": "Normal"}),
    ("senior_injured_dog", {"species": "Dog", "age_months": 96.0, "is_mixed_breed": True,
                             "is_neutered": True, "intake_type": "Stray", "intake_condition": "Injured"}),
    ("owner_surrender_sick_cat", {"species": "Cat", "age_months": 60.0, "is_mixed_breed": False,
                                   "is_neutered": False, "intake_type": "Owner_Surrender",
                                   "intake_condition": "Sick_or_Medical"}),
    ("unknown_optional_inputs_dog", {"species": "Dog", "age_months": None, "is_mixed_breed": None,
                                      "is_neutered": None, "intake_type": None, "intake_condition": None}),
]


def main() -> int:
    planner = CareRunwayPlanner()
    if not planner.available:
        raise SystemExit(f"care runway artifact unavailable: {planner._error}")
    examples = []
    for name, profile in PROFILES:
        typical = planner.score(**profile, daily_cost_cents=DAILY_COST_CENTS, currency="MYR",
                                scenario="typical")
        conservative = planner.score(**profile, daily_cost_cents=DAILY_COST_CENTS, currency="MYR",
                                     scenario="conservative")
        examples.append({
            "profile": name,
            "inputs": profile,
            "daily_cost_cents": DAILY_COST_CENTS,
            "currency": "MYR",
            "adoption_by_day": typical["adoption_by_day"],
            "other_exit_by_84": typical["other_exit_by_84"],
            "expected_days": typical["expected_days"],
            "median_days": typical["median_days"],
            "p10_days": typical["p10_days"],
            "p80_days": typical["p80_days"],
            "p90_days": typical["p90_days"],
            "expected_cost_cents": typical["expected_cost_cents"],
            "typical_target_cents": typical["typical_target_cents"],
            "conservative_target_cents": typical["conservative_target_cents"],
            "suggested_target_cents_typical_scenario": typical["suggested_target_cents"],
            "suggested_target_cents_conservative_scenario": conservative["suggested_target_cents"],
            "target_is_suggestion_only": True,
            "operator_override_allowed": True,
            "funding_coupling": "none",
        })
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Representative planning outputs from the shipped pure-Python artifact. Daily cost "
            "RM 25/day is illustrative and operator-supplied. Planning estimate from US public "
            "shelter data (Austin, Long Beach, Louisville) — not a Malaysian prediction and not a "
            "guarantee of fundraising coverage. It never sets eligibility, priority or funding."),
        "artifact": "src/pawdividend/models/care_runway_release_v1.json",
        "examples": examples,
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
    for ex in examples:
        print(f"{ex['profile']}: adopt28={ex['adoption_by_day']['day_28']} adopt84={ex['adoption_by_day']['day_84']} "
              f"expected={ex['expected_days']}d median={ex['median_days']}d p80={ex['p80_days']}d p90={ex['p90_days']}d "
              f"typical_target={ex['typical_target_cents']} conservative_target={ex['conservative_target_cents']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
