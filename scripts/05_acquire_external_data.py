"""CLI script 05: Acquire verified external open datasets and compute aggregate summaries."""

from __future__ import annotations

import time

from aifurgood.external_data import run_external_acquisition


def main() -> None:
    t0 = time.perf_counter()
    _, summary = run_external_acquisition(force_download=False)
    elapsed = time.perf_counter() - t0
    kl = summary["karlan_list_2007"]
    aac = summary["austin_animal_center_2013_2025"]
    print(f"External data acquisition & summary completed in {elapsed:.2f}s")
    print(
        f"Karlan & List (2007): rows={kl['row_count']}, cols={kl['column_count']}, "
        f"arms={[(a['arm'], a['n'], a['response_rate_pct'], a['mean_donation_usd']) for a in kl['arm_replication_table']]}"
    )
    print(
        f"Austin Animal Center (2013-2025): intakes={aac['intakes']['row_count']} "
        f"(unique={aac['intakes']['unique_animal_ids']}), "
        f"outcomes={aac['outcomes']['row_count']} "
        f"(unique={aac['outcomes']['unique_animal_ids']}), "
        f"shared_ids={aac['cross_table']['shared_animal_ids']}"
    )


if __name__ == "__main__":
    main()
