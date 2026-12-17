"""CLI script 11: Run Adoption difficulty experiments and ablations (EXP-001 to EXP-003)."""

from __future__ import annotations

import time

from aifurgood.models_adoption import run_adoption_experiments


def main() -> None:
    t0 = time.perf_counter()
    res = run_adoption_experiments(max_workers=6)
    elapsed = time.perf_counter() - t0
    print(f"Adoption experiments completed in {elapsed:.2f}s")
    for k, v in res["models_and_ablations"].items():
        ho = v["holdout"]
        print(
            f"  {k:32s} | QWK={ho['qwk_ordinal']:.4f} {ho['qwk_ordinal_ci95']} | "
            f"AUROC4={ho['class4_auroc']:.4f} | Brier4={ho['class4_brier']:.4f} | MAE={ho['ordinal_mae']:.4f}"
        )


if __name__ == "__main__":
    main()
