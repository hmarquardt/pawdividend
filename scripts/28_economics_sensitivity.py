"""Write the Phase 2C fundraising sustainability sensitivity artifact (hypothetical inputs)."""

from __future__ import annotations

from aifurgood.config import ARTIFACTS_PUBLIC_DIR
from aifurgood.governance import save_json, utc_now_iso
from pawdividend.sustainability import sustainability_model


def main() -> None:
    model = sustainability_model()
    payload = {"generated_utc": utc_now_iso(), **model}
    save_json(ARTIFACTS_PUBLIC_DIR / "phase2c_fundraising_sensitivity.json", payload)
    print("cost scenarios:")
    for name, row in model["cost_scenarios"].items():
        print(f"  {name}: standalone={row['standalone_cost_usd']} integrated={row['integrated_cost_usd']} "
              f"sponsor_match={row['hypothetical_sponsor_match_usd']} gifts={row['hypothetical_gross_gifts_usd']}")
    print("break-even:")
    for row in model["break_even"]:
        print(f"  {row['scenario']:12s} {row['mode']:10s} cost={row['monthly_cost_usd']:7.2f} "
              f"allowance_pct_beyond_5pct={row['admin_allowance_pct_needed_beyond_5pct_floor']:5.1f} "
              f"sponsors@50={row['platform_sponsors_at_50_usd_needed_beyond_5pct_allowance']:3d} "
              f"charities@40={row['participating_charities_at_40_usd_needed_beyond_5pct_allowance']:3d} "
              f"covered_by_grid={row['covered_by_max_grid']}")
    print("support grid rows:", len(model["support_grid"]),
          "max grid support (expected):", model["assumptions"]["expected_scenario_max_grid_support_usd"])


if __name__ == "__main__":
    main()
