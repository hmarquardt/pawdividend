"""CLI script 02: PetFinder Adoption Prediction aggregate EDA."""

from __future__ import annotations

import time

from aifurgood.eda_adoption import run_eda_adoption


def main() -> None:
    t0 = time.perf_counter()
    res = run_eda_adoption(max_workers=6)
    elapsed = time.perf_counter() - t0
    rc = res["rescuer_clustering_and_leakage"]
    cv = res["recommended_cv_strategy"]
    print(f"Adoption EDA completed in {elapsed:.2f}s")
    print(
        f"Rescuers: train={rc['train_unique_rescuers']}, test={rc['test_unique_rescuers']}, "
        f"overlap={rc['train_test_rescuer_overlap']}, Gini={rc['train_gini_concentration']}, "
        f"ANOVA_R2(>=5)={rc['target_homogeneity_min5'].get('anova_r2')}"
    )
    print(f"5-fold StratifiedGroupKFold max rescuer overlap: {cv['max_rescuer_overlap_across_folds']}")


if __name__ == "__main__":
    main()
