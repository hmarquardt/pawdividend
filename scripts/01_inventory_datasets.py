"""CLI script 01: Recursive dataset inventory and integrity validation."""

from __future__ import annotations

import time
import tracemalloc

from aifurgood.inventory import run_inventory


def main() -> None:
    tracemalloc.start()
    t0 = time.perf_counter()
    inv = run_inventory(max_workers=6)
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    ds = inv["directory_summary"]
    ad = inv["adoption_prediction"]
    pw = inv["pawpularity_score"]
    print(f"Inventory completed in {elapsed:.2f}s (peak traced RAM {peak / 1024**2:.1f} MB)")
    print(
        f"Combined competition files: {ds['combined_competition_files']} "
        f"({ds['combined_competition_gb']} GB), adoption_empty={ds['adoption_prediction_is_empty']}"
    )
    print(
        f"Adoption train={ad['tabular']['train']['row_count']}, "
        f"test={ad['tabular']['test']['row_count']}, "
        f"train_imgs={ad['media_and_json']['train_images']['file_count']} "
        f"(corrupt={ad['media_and_json']['train_images']['corrupt_count']}), "
        f"test_imgs={ad['media_and_json']['test_images']['file_count']} "
        f"(corrupt={ad['media_and_json']['test_images']['corrupt_count']})"
    )
    print(
        f"Pawpularity train={pw['tabular']['train']['row_count']}, "
        f"test={pw['tabular']['test']['row_count']}, "
        f"train_imgs={pw['images']['train']['file_count']} "
        f"(corrupt={pw['images']['train']['corrupt_count']})"
    )


if __name__ == "__main__":
    main()
