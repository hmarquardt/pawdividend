"""Generate a CycloneDX-shaped SBOM for the PawDividend runtime release candidate."""

from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
from pathlib import Path

from aifurgood.config import ARTIFACTS_PUBLIC_DIR
from aifurgood.governance import utc_now_iso

ROOT = Path(__file__).resolve().parents[1]


def _license(dist) -> str:
    meta = dist.metadata
    for key in ("License-Expression", "License"):
        value = meta.get(key)
        if value:
            return str(value).split("\n")[0][:120]
    classifiers = [c for c in (meta.get_all("Classifier") or []) if c.startswith("License ::")]
    return classifiers[0].split("::")[-1].strip() if classifiers else "UNKNOWN"


def main() -> None:
    requirements = [line.strip() for line in (ROOT / "requirements-serving.txt").read_text().splitlines() if line.strip()]
    components = []
    for line in requirements:
        name, version = line.split("==")
        try:
            dist = md.distribution(name)
            license_value = _license(dist)
        except md.PackageNotFoundError:
            license_value = "NOT_INSTALLED"
        components.append({
            "type": "library", "name": name, "version": version,
            "licenses": [{"license": {"name": license_value}}],
            "purl": f"pkg:pypi/{name}@{version}",
        })
    manifest = json.loads((ARTIFACTS_PUBLIC_DIR / "phase2c_runtime_release_manifest.json").read_text())
    payload = {
        "bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
        "metadata": {
            "timestamp": utc_now_iso(),
            "component": {
                "type": "application", "name": "pawdividend",
                "version": "phase-2c-local-candidate",
                "licenses": [{"license": {"name": "MIT"}}],
                "supplier": {"name": "Elastic Banana"},
            },
            "properties": [{"name": "parent_brand", "value": "Elastic Banana"}],
        },
        "components": components,
        "dependencies": [],
        "metadata_extra": {
            "runtime_files": [{"path": e["path"], "sha256": e["sha256"]} for e in manifest["runtime_files"]],
            "sbom_sha256_note": "Generated from installed distribution metadata; re-run after any lock change.",
            "os_package_scan": "NOT RUN — requires the chosen hosting image (gate G5)",
        },
    }
    out = ARTIFACTS_PUBLIC_DIR / "phase2c_sbom.json"
    out.write_text(json.dumps(payload, indent=1) + "\n")
    print(f"sbom components={len(components)} runtime_files={len(manifest['runtime_files'])} -> {out.name}")
    print(f"sha256={hashlib.sha256(out.read_bytes()).hexdigest()[:16]}")


if __name__ == "__main__":
    main()
