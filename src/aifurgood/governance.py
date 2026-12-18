"""Governance, hashing, schema validation, and leakage-scanning utilities."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:  # Phase 2F: POSIX-only; absent in Cloudflare Python Workers (Pyodide)
    import resource
except ImportError:  # pragma: no cover - Workers runtime
    resource = None  # type: ignore[assignment]

try:  # Phase 2F: optional; absent in Pyodide
    import psutil
except ImportError:  # pragma: no cover - Workers runtime
    psutil = None  # type: ignore[assignment]

from aifurgood.config import ARTIFACTS_PUBLIC_DIR, PROJECT_ROOT, RESEARCH_DIR

VALID_EVIDENCE_TYPES: frozenset[str] = frozenset(
    {"observed", "derived", "estimated", "synthetic"}
)
VALID_PUBLISHABILITY: frozenset[str] = frozenset({"public_aggregate", "private_local"})

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<![0-9A-Za-z])(?:\+?60[-.\s]?1[0-9][-.\s]?\d{3,4}[-.\s]?\d{4}|01[0-9][-.\s]?\d{7,8})(?![0-9A-Za-z])"
)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def _hash_file(path: Path, algorithm: str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file using 1 MiB streaming chunks."""
    return _hash_file(path, "sha256")


def md5_file(path: Path) -> str:
    """Compute MD5 hex digest of a file using 1 MiB streaming chunks."""
    return _hash_file(path, "md5")


def directory_digest(directory: Path) -> dict[str, Any]:
    """Compute deterministic file count, total bytes, and structural SHA-256 digest."""
    entries: list[tuple[str, int]] = []
    total_bytes = 0
    for p in sorted(directory.rglob("*")):
        if p.is_file():
            rel = p.relative_to(directory).as_posix()
            size = p.stat().st_size
            entries.append((rel, size))
            total_bytes += size

    h = hashlib.sha256()
    for rel, size in entries:
        h.update(f"{rel}:{size}\n".encode("utf-8"))

    return {
        "directory": str(directory.relative_to(PROJECT_ROOT))
        if directory.is_relative_to(PROJECT_ROOT)
        else str(directory),
        "file_count": len(entries),
        "total_bytes": total_bytes,
        "structural_sha256": h.hexdigest(),
    }


def save_json(path: Path, data: Any) -> None:
    """Write JSON deterministically with sorted keys and UTF-8 encoding."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def load_json(path: Path) -> Any:
    """Read a JSON file."""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_experiment_record(
    record: dict[str, Any], schema_path: Path | None = None
) -> list[str]:
    """Validate an experiment record against required fields, types, and enums."""
    errors: list[str] = []
    required_fields = (
        "experiment_id",
        "hypothesis_id",
        "timestamp_utc",
        "seed",
        "dataset_id",
        "dataset_checksum_sha256",
        "split_strategy",
        "model_family",
        "evidence_type",
        "publishability",
        "leakage_checks_passed",
        "metrics",
        "resource_usage",
    )
    for field in required_fields:
        if field not in record:
            errors.append(f"Missing required field: {field}")

    if "experiment_id" in record and not re.match(
        r"^EXP-\d{3}(?:-[A-Za-z0-9_]+)?$", str(record["experiment_id"])
    ):
        errors.append("experiment_id must match pattern ^EXP-\\d{3}(?:-[A-Za-z0-9_]+)?$")

    if "hypothesis_id" in record and not re.match(
        r"^H[1-9]\d*$", str(record["hypothesis_id"])
    ):
        errors.append("hypothesis_id must match pattern ^H[1-9]\\d*$")

    if "seed" in record and (not isinstance(record["seed"], int) or record["seed"] < 0):
        errors.append("seed must be a non-negative integer")

    if "evidence_type" in record and record["evidence_type"] not in VALID_EVIDENCE_TYPES:
        errors.append(
            f"evidence_type must be one of {sorted(VALID_EVIDENCE_TYPES)}, got {record['evidence_type']}"
        )

    if "publishability" in record and record["publishability"] not in VALID_PUBLISHABILITY:
        errors.append(
            f"publishability must be one of {sorted(VALID_PUBLISHABILITY)}, got {record['publishability']}"
        )

    if "leakage_checks_passed" in record and not isinstance(
        record["leakage_checks_passed"], bool
    ):
        errors.append("leakage_checks_passed must be a boolean")

    if "metrics" in record:
        if not isinstance(record["metrics"], dict) or len(record["metrics"]) == 0:
            errors.append("metrics must be a non-empty dictionary")

    if "resource_usage" in record:
        ru = record["resource_usage"]
        if not isinstance(ru, dict) or "wall_seconds" not in ru or "peak_rss_mb" not in ru:
            errors.append("resource_usage must contain wall_seconds and peak_rss_mb")

    if schema_path is not None and schema_path.exists():
        import jsonschema

        schema = load_json(schema_path)
        validator = jsonschema.Draft202012Validator(schema)
        for err in validator.iter_errors(record):
            errors.append(f"Schema error at {list(err.path)}: {err.message}")

    return errors


def get_process_peak_rss_mb() -> float:
    """Return actual OS process peak resident set size in MiB."""
    if resource is None:  # pragma: no cover - Workers runtime
        raise RuntimeError("resource usage is not available in this runtime")
    maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return round(maxrss / (1024.0 * 1024.0), 2)
    return round(maxrss / 1024.0, 2)


def get_current_rss_mb() -> float:
    """Return current OS process resident set size in MiB."""
    if psutil is None:  # pragma: no cover - Workers runtime
        raise RuntimeError("process memory is not available in this runtime")
    return round(psutil.Process().memory_info().rss / (1024.0 * 1024.0), 2)


def write_experiment_record(
    record: dict[str, Any],
    output_dir: Path | None = None,
    schema_path: Path | None = None,
) -> Path:
    """Validate an experiment record against schema and write to artifacts/public/experiments."""
    target_schema = schema_path or (RESEARCH_DIR / "experiment-result-schema.json")
    errors = validate_experiment_record(record, schema_path=target_schema)
    if errors:
        raise ValueError(f"Invalid experiment record {record.get('experiment_id')}: {errors}")
    out_dir = output_dir or (ARTIFACTS_PUBLIC_DIR / "experiments")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{record['experiment_id']}.json"
    save_json(out_path, record)
    return out_path


def scan_text_for_restricted_leaks(
    text: str, forbidden_ids: set[str] | None = None
) -> list[str]:
    """Scan publishable text for emails, Malaysian phone numbers, or forbidden competition IDs."""
    findings: list[str] = []

    emails = EMAIL_RE.findall(text)
    if emails:
        findings.append(f"Found email-like pattern count={len(emails)}")

    phones = PHONE_RE.findall(text)
    if phones:
        findings.append(f"Found Malaysian phone-like pattern count={len(phones)}")

    if forbidden_ids:
        matched_count = 0
        for fid in forbidden_ids:
            if len(fid) >= 8 and re.search(rf"(?<![A-Za-z0-9]){re.escape(fid)}(?![A-Za-z0-9])", text):
                matched_count += 1
        if matched_count > 0:
            findings.append(f"Found forbidden competition record IDs count={matched_count}")

    return findings


def export_environment_lock(output_path: Path) -> dict[str, Any]:
    """Export Python runtime, architecture, uv.lock SHA-256, and installed packages."""
    lock_path = PROJECT_ROOT / "uv.lock"
    uv_lock_sha256 = sha256_file(lock_path) if lock_path.exists() else None
    pyproject_path = PROJECT_ROOT / "pyproject.toml"
    pyproject_sha256 = sha256_file(pyproject_path) if pyproject_path.exists() else None

    packages: dict[str, str] = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            packages[name.lower()] = dist.version

    payload: dict[str, Any] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "python": {
            "version": sys.version.split()[0],
            "full_version": sys.version,
            "implementation": platform.python_implementation(),
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "lockfiles": {
            "pyproject_sha256": pyproject_sha256,
            "uv_lock_sha256": uv_lock_sha256,
            "uv_lock_exists": lock_path.exists(),
        },
        "package_count": len(packages),
        "packages": dict(sorted(packages.items())),
    }
    save_json(output_path, payload)
    return payload
