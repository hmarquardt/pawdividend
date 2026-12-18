"""Verify the PawDividend release candidate: allowlist, exclusions, leaks, secrets, docs."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from pawdividend.config import PROJECT_ROOT, index_has_static_preview_marker

MANIFEST = PROJECT_ROOT / "artifacts" / "public" / "phase2c_runtime_release_manifest.json"
DIST = PROJECT_ROOT / "dist"
SECRET_PATTERNS = (
    re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(rb"sk_live_[A-Za-z0-9]{10,}"),
)
FORBIDDEN_DIST_SUFFIXES = (".md", ".db", ".sqlite", ".onnx", ".pkl", ".npy", ".parquet", ".zip", ".env")
REQUIRED_DOCS = (
    "LICENSE", "LICENSE-DOCS", "THIRD_PARTY_NOTICES.md", "README.md", "AGENTS.md",
    "doc/deployment.md", "doc/release-allowlist.md", "doc/integration-guide.md",
    "doc/web-project-standard-compliance.md", "doc/physical-device-acceptance-checklist.md",
    "doc/contributor-provenance.md", "doc/advisory-model-card.md",
)
ACTIVE_TEXT = (
    "README.md", "AGENTS.md", "reports/demo-storyboard.md",
    "research/phase-2b-claims-and-economics.md", "doc/product-definition.md",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    # Phase 4.1 invariant: a deployable artifact must never be a static preview build.
    _index = PROJECT_ROOT / "dist" / "index.html"
    if _index.exists() and index_has_static_preview_marker(_index.read_text(encoding="utf-8", errors="replace")):
        raise SystemExit(
            "production dist/index.html contains the static-preview marker; rebuild with "
            "scripts/30_build_release_artifact.py (without --static-preview)"
        )
    errors: list[str] = []
    checked = 0
    if not MANIFEST.is_file():
        print("ERROR: runtime manifest missing; run scripts/30_build_release_artifact.py")
        return 1
    manifest = json.loads(MANIFEST.read_text())
    for entry in manifest["runtime_files"]:
        path = PROJECT_ROOT / entry["path"]
        checked += 1
        if not path.is_file():
            errors.append(f"missing runtime file: {entry['path']}")
            continue
        if sha256(path) != entry["sha256"]:
            errors.append(f"hash drift: {entry['path']}")
        if entry["path"].startswith("artifacts/private") or "/data/" in f"/{entry['path']}":
            errors.append(f"forbidden path in allowlist: {entry['path']}")
    if DIST.is_dir():
        for path in DIST.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() in FORBIDDEN_DIST_SUFFIXES or path.name.startswith(".env"):
                errors.append(f"forbidden file in dist: {path.relative_to(DIST)}")
            if any(part in {"notebooks", "reports", "data", "skills", "tests"} for part in path.parts):
                errors.append(f"forbidden directory in dist: {path.relative_to(DIST)}")
    for doc in REQUIRED_DOCS:
        if not (PROJECT_ROOT / doc).is_file():
            errors.append(f"required document missing: {doc}")
    for rel in ACTIVE_TEXT:
        body = (PROJECT_ROOT / rel).read_text(errors="ignore").lower() if (PROJECT_ROOT / rel).exists() else ""
        if "falsif" in body:
            errors.append(f"stale 'falsif' wording in {rel}")
    for rel in ACTIVE_TEXT + ("THIRD_PARTY_NOTICES.md", "doc/contributor-provenance.md"):
        text = (PROJECT_ROOT / rel).read_text(errors="ignore").encode() if (PROJECT_ROOT / rel).exists() else b""
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"secret pattern in {rel}")
    for path in DIST.rglob("*") if DIST.is_dir() else []:
        if path.is_file() and path.suffix.lower() in {".html", ".js", ".css", ".json", ".txt"}:
            blob = path.read_bytes()
            for pattern in SECRET_PATTERNS:
                if pattern.search(blob):
                    errors.append(f"secret pattern in dist/{path.relative_to(DIST)}")
    # Restricted-identifier leak scan when the local archives happen to be present.
    scanned = 0
    data_root = PROJECT_ROOT / "data"
    needles: set[str] = set()
    if data_root.is_dir():
        import csv as _csv
        for csv_path in sorted(data_root.rglob("*.csv")):
            try:
                with csv_path.open(newline="", encoding="utf-8", errors="ignore") as handle:
                    reader = _csv.DictReader(handle)
                    for index, row in enumerate(reader):
                        for key in ("PetID", "RescuerID", "Id"):
                            value = (row.get(key) or "").strip()
                            if len(value) >= 8:
                                needles.add(value)
                        if index > 400 or len(needles) > 200:
                            break
            except Exception:
                continue
        sample = list(sorted(needles))[:200]
        targets = [path for path in (PROJECT_ROOT / "src/pawdividend").rglob("*")
                   if path.is_file() and path.suffix in {".py", ".js", ".html", ".css", ".json"}]
        targets += [p for p in (PROJECT_ROOT / "artifacts/public").glob("*.json")]
        targets += [p for p in (PROJECT_ROOT / "notebooks").glob("*.ipynb")]
        targets += [PROJECT_ROOT / "README.md"]
        for target in targets:
            text = target.read_text(errors="ignore")
            scanned += 1
            for needle in sample:
                if needle in text:
                    errors.append(f"restricted identifier leak in {target.relative_to(PROJECT_ROOT)}")
                    break
    report = {
        "runtime_files_checked": checked,
        "files_scanned_for_leaks": scanned,
        "leak_needles_sampled": len(needles),
        "errors": errors,
        "passed": not errors,
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
