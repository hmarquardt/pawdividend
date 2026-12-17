"""CLI script 03: PetFinder Pawpularity aggregate EDA."""

from __future__ import annotations

import time

from aifurgood.eda_pawpularity import run_eda_pawpularity


def main() -> None:
    t0 = time.perf_counter()
    res = run_eda_pawpularity(max_workers=6)
    elapsed = time.perf_counter() - t0
    td = res["target_distribution"]["quantiles"]
    sig = res["tabular_flags_cv_signal"]
    dup = res["duplicate_and_leakage_analysis"]
    vb = res["lightweight_vision_benchmark"]
    print(f"Pawpularity EDA completed in {elapsed:.2f}s")
    print(
        f"Score mean={td['mean']}, std={td['std']}, median={td['median']}, "
        f"eq_100={res['target_distribution']['boundary_spikes']['eq_100_pct']}%"
    )
    print(
        f"12-flag Ridge OOF RMSE={sig['ridge_12_flags_oof_rmse']} vs "
        f"Mean RMSE={sig['constant_mean_oof_rmse']} (R2={sig['ridge_12_flags_oof_r2']})"
    )
    print(
        f"Near-dups: dhash<=4 pairs={dup['dhash_le_4_pair_count']}, "
        f"clusters={dup['combined_near_dup_cluster_count_size_ge_2']}, "
        f"max_fold_cluster_overlap={sig['max_cluster_overlap_across_folds']}"
    )
    print(f"Vision decode benchmark: {vb['images_per_second_single_thread']} img/s")


if __name__ == "__main__":
    main()
