"""CLI script 08: Extract frozen MobileNetV3-Large and ConvNeXt-Tiny embeddings."""

from __future__ import annotations

import time

from aifurgood.embeddings import run_extract_embeddings


def main() -> None:
    t0 = time.perf_counter()
    res = run_extract_embeddings(batch_size=64)
    elapsed = time.perf_counter() - t0
    m = res["models"]
    print(
        f"Embeddings extracted in {elapsed:.2f}s on {res['device']} "
        f"(peak RSS {res['peak_process_rss_mb']:.1f} MB)"
    )
    print(
        f"MobileNetV3-Large: paw={m['mobilenet_v3_large']['paw_train_shape']} "
        f"({m['mobilenet_v3_large']['paw_train_img_per_sec']} img/s), "
        f"ad={m['mobilenet_v3_large']['ad_train_primary_shape']}, "
        f"cand={m['mobilenet_v3_large']['cand_matched_shape']}"
    )
    print(
        f"ConvNeXt-Tiny: paw={m['convnext_tiny']['paw_train_shape']} "
        f"({m['convnext_tiny']['paw_train_img_per_sec']} img/s), "
        f"ad={m['convnext_tiny']['ad_train_primary_shape']}"
    )


if __name__ == "__main__":
    main()
