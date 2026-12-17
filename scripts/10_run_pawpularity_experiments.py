"""CLI script 10: Run Pawpularity vision experiments (EXP-005, EXP-006, EXP-007)."""

from __future__ import annotations

import time

from aifurgood.models_vision import run_pawpularity_experiments


def main() -> None:
    t0 = time.perf_counter()
    res = run_pawpularity_experiments(max_workers=6)
    elapsed = time.perf_counter() - t0
    e5 = res["exp005"]
    best = e5["best_model_name"]
    print(f"Pawpularity experiments completed in {elapsed:.2f}s")
    print(
        f"EXP-005 best={best}: dev_OOF_RMSE={e5['models'][best]['dev_oof']['rmse']}, "
        f"holdout_RMSE={e5['models'][best]['holdout']['rmse']} "
        f"(CI95={e5['models'][best]['holdout']['rmse_ci95']}), "
        f"holdout_rho={e5['models'][best]['holdout']['spearman_rho']}, "
        f"gate_lt_19.09={e5['preregistered_rmse_gate_19_09_passed']}"
    )
    print(
        f"EXP-006 400px holdout RMSE={res['exp006']['aligned_400px_convnext_ridge']['holdout']['rmse']} "
        f"(delta={res['exp006']['holdout_rmse_delta_400px_minus_full']})"
    )
    print(
        f"EXP-007 transfer-safe holdout RMSE={res['exp007_transfer']['transfer_safe_400px_convnext_ridge']['holdout']['rmse']}, "
        f"derived p_hat vs AdoptionSpeed rho={res['exp007_transfer']['non_overlapping_adoption_disparities']['spearman_p_hat_vs_adoptionspeed_non_overlap']}"
    )


if __name__ == "__main__":
    main()
