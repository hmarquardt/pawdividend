"""CLI script 04: Cross-dataset linkage and domain-shift analysis."""

from __future__ import annotations

import time

from aifurgood.eda_cross_dataset import run_eda_cross_dataset


def main() -> None:
    t0 = time.perf_counter()
    res = run_eda_cross_dataset(max_workers=6)
    elapsed = time.perf_counter() - t0
    idc = res["identifier_comparison"]
    ov = res["image_overlap_comparison"]
    print(f"Cross-dataset EDA completed in {elapsed:.2f}s")
    print(
        f"ID formats: adoption={idc['adoption_petid_format']['regex_pattern_summary']}, "
        f"pawpularity={idc['pawpularity_id_format']['regex_pattern_summary']}, "
        f"id_overlap={idc['exact_id_overlap_count']}"
    )
    print(
        f"Image overlaps across {ov['adoption_total_images_checked']} x "
        f"{ov['pawpularity_total_images_checked']}: "
        f"exact_sha256={ov['exact_sha256_unique_hash_overlap']}, "
        f"dhash<=4(paw)={ov['dhash_le_4_pawpularity_matched_images']}, "
        f"dhash<=6(paw)={ov['dhash_le_6_pawpularity_matched_images']}, "
        f"linkage_exists={res['legitimate_record_linkage_exists']}"
    )


if __name__ == "__main__":
    main()
