"""CLI script 07: Build immutable Phase 0B split manifests."""

from __future__ import annotations

import time

from aifurgood.governance import get_process_peak_rss_mb
from aifurgood.splits import run_build_split_manifests


def main() -> None:
    t0 = time.perf_counter()
    summary = run_build_split_manifests(max_workers=6)
    elapsed = time.perf_counter() - t0
    ad = summary["adoption"]
    pw = summary["pawpularity"]
    kl = summary["karlan_list_2007"]
    print(f"Split manifests built in {elapsed:.2f}s (peak RSS {get_process_peak_rss_mb():.1f} MB)")
    print(
        f"Adoption: total={ad['total_rows']}, dev={ad['dev_rows']}, holdout={ad['holdout_rows']}, "
        f"comps={ad['unique_connected_components']}, max_comp={ad['max_component_size']}, "
        f"skipped_generic_hashes={ad['skipped_generic_hashes_gt20_rescuers']}"
    )
    print(
        f"Pawpularity: total={pw['total_rows']}, clusters={pw['unique_near_dup_clusters_dhash_phash_le6']}, "
        f"transfer_excluded={pw['transfer_safe_split']['excluded_rows_with_cluster_expansion']} "
        f"({pw['transfer_safe_split']['excluded_pct']}%), retained={pw['transfer_safe_split']['retained_rows']}"
    )
    print(
        f"Karlan & List: total={kl['total_rows']}, dev={kl['dev_rows']}, holdout={kl['holdout_rows']}"
    )


if __name__ == "__main__":
    main()
