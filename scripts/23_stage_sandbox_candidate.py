"""Assemble an allowlisted local sandbox specimen for review."""

import argparse
import hashlib
import importlib.metadata as metadata
import json
import re
import shutil
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_MODULES = (
    "__init__", "allocation_research", "app", "charity_admin", "config", "db", "demo_data",
    "eligibility", "intelligence", "ledger", "payment_adapter", "privacy", "receipts",
    "reconciliation", "sandbox",
)
DIRECT_REQUIREMENTS = ("cryptography", "fastapi", "numpy", "pillow", "psutil", "uvicorn")


def pinned_requirements():
    queue = list(DIRECT_REQUIREMENTS)
    resolved = {}
    while queue:
        name = canonicalize_name(queue.pop())
        if name in resolved:
            continue
        package = metadata.distribution(name)
        resolved[name] = package.version
        for item in package.requires or []:
            req = Requirement(item)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                queue.append(req.name)
    return resolved


def stage(destination):
    register = (ROOT / "research/demo-asset-license-register.md").read_text()
    portraits = re.findall(r"\| `(pet_\w+\.png)`.*?\| `([a-f0-9]{16})` \|", register)
    if len(portraits) != 16:
        raise ValueError("Expected the 16 registered portraits.")
    static = Path("src/pawdividend/static")
    paths = [
        Path("THIRD_PARTY_NOTICES.md"), Path("scripts/run_pawdividend_app.py"),
        *(Path(f"src/aifurgood/{name}.py") for name in ("__init__", "config", "governance")),
        *(Path(f"src/pawdividend/{name}.py") for name in RUNTIME_MODULES),
        *(static / name for name in ("app.js", "index.html", "styles.css", "sw.js", "manifest.json")),
        Path("artifacts/public/phase2b_resources_and_economics.json"),
    ]
    for name, prefix in portraits:
        relative = static / "demo_images" / name
        if not hashlib.sha256((ROOT / relative).read_bytes()).hexdigest().startswith(prefix):
            raise ValueError("A registered portrait failed its hash check.")
        paths.append(relative)

    destination.mkdir(mode=0o700, exist_ok=False)
    for rel in paths:
        source = ROOT / rel
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Unavailable or symbolic candidate file: {rel}")
        output = destination / rel
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, output)

    requirements = pinned_requirements()
    (destination / "requirements-serving.txt").write_text("".join(
        f"{name}=={version}\n" for name, version in sorted(requirements.items())
    ))
    manifest = {
        "files": {str(p.relative_to(destination)): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(destination.rglob("*")) if p.is_file()},
        "dependencies": requirements,
        "scope": "Local candidate on the current platform. Publication terms and independent review pending.",
    }
    (destination / "manifest-review.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New local directory to assemble for review.")
    args = parser.parse_args()
    files = stage(args.output)
    print(f"Staged {len(files['files'])} allowlisted files and {len(files['dependencies'])} pinned packages.")
