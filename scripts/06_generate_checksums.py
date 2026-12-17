"""CLI script 06: Generate dataset checksums and environment lock summary."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PUBLIC_DIR,
    DOC_DIR,
    EXTERNAL_DATA_DIR,
    PAWPULARITY_DIR,
    PROJECT_ROOT,
)
from aifurgood.governance import (
    directory_digest,
    export_environment_lock,
    save_json,
    sha256_file,
    utc_now_iso,
)


def _file_record(path: Path) -> dict[str, Any]:
    return {
        "path": str(path.relative_to(PROJECT_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def main() -> None:
    tabular_files = sorted(
        list(ADOPTION_DIR.glob("*.csv"))
        + list((ADOPTION_DIR / "train").glob("*.csv"))
        + list((ADOPTION_DIR / "test").glob("*.csv"))
        + list(PAWPULARITY_DIR.glob("*.csv"))
        + list(DOC_DIR.glob("*.md"))
    )
    external_files = sorted(
        p for p in EXTERNAL_DATA_DIR.rglob("*") if p.is_file() and not p.name.startswith(".")
    )

    media_dirs = [
        ADOPTION_DIR / "train_images",
        ADOPTION_DIR / "test_images",
        ADOPTION_DIR / "train_metadata",
        ADOPTION_DIR / "test_metadata",
        ADOPTION_DIR / "train_sentiment",
        ADOPTION_DIR / "test_sentiment",
        PAWPULARITY_DIR / "train",
        PAWPULARITY_DIR / "test",
    ]

    payload = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "competition_and_doc_files": [_file_record(p) for p in tabular_files],
        "external_data_files": [_file_record(p) for p in external_files],
        "media_directory_digests": [directory_digest(d) for d in media_dirs if d.exists()],
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "dataset_checksums.json", payload)
    env_lock = export_environment_lock(ARTIFACTS_PUBLIC_DIR / "environment_lock_summary.json")
    print(
        f"Checksums generated: {len(payload['competition_and_doc_files'])} competition/doc files, "
        f"{len(payload['external_data_files'])} external files, "
        f"{len(payload['media_directory_digests'])} media dirs."
    )
    print(
        f"Environment lock exported: Python {env_lock['python']['version']}, "
        f"{env_lock['package_count']} packages, uv_lock_sha256={env_lock['lockfiles']['uv_lock_sha256'][:12]}..."
    )


if __name__ == "__main__":
    main()
