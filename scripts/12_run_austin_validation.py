"""CLI script 12: Run Austin Animal Center episode construction & external validation (EXP-004)."""

from __future__ import annotations

import time

from aifurgood.austin_validation import run_austin_validation


def main() -> None:
    t0 = time.perf_counter()
    res = run_austin_validation()
    elapsed = time.perf_counter() - t0
    aud = res["episode_construction_audit"]
    tv = res["temporal_validation_2013_2022_vs_2023_2025"]
    print(f"Austin external validation completed in {elapsed:.2f}s")
    print(
        f"Episodes={aud['total_episodes_constructed']}, clean_dog_cat={aud['dog_cat_clean_episodes']}, "
        f"left_trunc={aud['left_truncated_outcomes_before_first_intake']}, "
        f"right_censored={aud['right_censored_at_cutoff']}, "
        f"ambig_multi={aud['ambiguous_multi_outcome_intervals']}"
    )
    print(
        f"30d Adoption LightGBM (unseen 2023-2025): AUROC={tv['adopted_30d']['lgbm_holdout_unseen_animals_only']['auroc']} "
        f"{tv['adopted_30d']['lgbm_holdout_unseen_animals_only']['auroc_ci95']}, "
        f"90d AUROC={tv['adopted_90d']['lgbm_holdout_unseen_animals_only']['auroc']}"
    )


if __name__ == "__main__":
    main()
