"""Build the local release artifact (static surface) and the runtime allowlist manifest.

Writes:
  <out>/...                      static PWA surface for the web-standard validator
  artifacts/public/phase2c_runtime_release_manifest.json

Refuses to copy data/, artifacts/private/, notebooks/, reports/, skills/, databases,
archives, model checkpoints or environment files. Never deploys anything.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

from pawdividend.app import render_404_html, render_index_html
from pawdividend.config import (
    STATIC_PREVIEW_MARKER, index_has_static_preview_marker,
    AUSTIN_ADVISORY_MODEL_PATH,
    CARE_RUNWAY_MODEL_PATH,
    CANONICAL_ORIGIN,
    PARENT_BRAND,
    PROJECT_ROOT,
    STATIC_DIR,
)

MANIFEST_OUT = PROJECT_ROOT / "artifacts" / "public" / "phase2c_runtime_release_manifest.json"

FORBIDDEN_PARTS = (
    "data", ".git", ".venv", "artifacts/private", "notebooks", "reports", "skills",
    "tests", "__pycache__", ".pytest_cache",
)
FORBIDDEN_SUFFIXES = (
    ".db", ".sqlite", ".parquet", ".npy", ".onnx", ".pt", ".pth", ".pkl", ".joblib",
    ".zip", ".tar", ".gz", ".env", ".md",
)
SERVER_MODULES = (
    "__init__", "advisory", "allocation_research", "app", "care_runway", "charity_admin", "config", "db",
    "demo_data", "eligibility", "intelligence", "ledger", "payment_adapter", "portability",
    "privacy", "receipts", "reconciliation", "sandbox", "storage", "sustainability",
)
SHARED_MODULES = ("aifurgood/__init__.py", "aifurgood/config.py", "aifurgood/governance.py")
STATIC_FILES = (
    "app.js", "analytics.js", "index.html", "styles.css", "sw.js", "manifest.json",
    "hero-cat.png", "social-card.png", "icon-192.png", "icon-512.png",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class _Request:
    """Minimal request stub so the renderers can run without a live server."""

    class _URL:
        hostname = "pawdividend.elasticbanana.com"
        scheme = "https"
        path = "/"

    url = _URL()


def build_runtime_allowlist() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for name in SERVER_MODULES:
        entries.append({"path": f"src/pawdividend/{name}.py", "role": "server"})
    for rel in SHARED_MODULES:
        entries.append({"path": f"src/{rel}", "role": "server"})
    for name in STATIC_FILES:
        entries.append({"path": f"src/pawdividend/static/{name}", "role": "static"})
    for portrait in sorted((STATIC_DIR / "demo_images").glob("pet_*.png")):
        entries.append({"path": f"src/pawdividend/static/demo_images/{portrait.name}",
                        "role": "fixture-image"})
    entries.append({
        "path": str(AUSTIN_ADVISORY_MODEL_PATH.relative_to(PROJECT_ROOT)),
        "role": "advisory-model",
    })
    entries.append({
        "path": str(CARE_RUNWAY_MODEL_PATH.relative_to(PROJECT_ROOT)),
        "role": "planning-model",
    })
    for rel in ("scripts/run_pawdividend_app.py", "requirements-serving.txt", "LICENSE"):
        entries.append({"path": rel, "role": "runtime-support"})
    for entry in entries:
        path = PROJECT_ROOT / entry["path"]
        if not path.is_file():
            raise SystemExit(f"missing runtime file: {entry['path']}")
        segment_ban = {"data", ".git", ".venv", "notebooks", "reports", "skills", "tests",
                       "__pycache__", ".pytest_cache"}
        segments = set(Path(entry["path"]).parts)
        if segments & segment_ban or entry["path"].startswith("artifacts/private"):
            raise SystemExit(f"forbidden path in allowlist: {entry['path']}")
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            raise SystemExit(f"forbidden suffix in allowlist: {entry['path']}")
        entry["sha256"] = sha256(path)
        entry["bytes"] = str(path.stat().st_size)
    return entries


def build_dist(destination: Path, *, static_preview: bool = False) -> dict:
    """Write the static surface. The static-preview marker is ONLY added when the
    caller explicitly requests a design-preview build (--static-preview)."""
    destination.mkdir(parents=True, exist_ok=True)
    static_out = destination / "static"
    static_out.mkdir(exist_ok=True)
    request = _Request()
    index_html = render_index_html(request)
    if static_preview:
        index_html = index_html.replace(
            "</head>", f'  <meta name="{STATIC_PREVIEW_MARKER}" content="true">\n</head>', 1
        )
    elif index_has_static_preview_marker(index_html):
        raise SystemExit(
            "refusing to build a production artifact containing the static-preview marker"
        )
    (destination / "index.html").write_text(index_html, encoding="utf-8")
    (destination / "404.html").write_text(render_404_html(request), encoding="utf-8")
    for name in ("manifest.json", "sw.js"):
        shutil.copy2(STATIC_DIR / name, destination / name)
    for name in ("app.js", "analytics.js", "styles.css", "sw.js", "manifest.json",
                 "hero-cat.png", "social-card.png", "icon-192.png", "icon-512.png"):
        shutil.copy2(STATIC_DIR / name, static_out / name)
    (static_out / "demo_images").mkdir(exist_ok=True)
    for portrait in sorted((STATIC_DIR / "demo_images").glob("pet_*.png")):
        shutil.copy2(portrait, static_out / "demo_images" / portrait.name)
    (destination / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /demo_images/\n"
        f"Sitemap: {CANONICAL_ORIGIN}/sitemap.xml\n",
        encoding="utf-8",
    )
    (destination / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{CANONICAL_ORIGIN}/</loc></url>\n</urlset>\n",
        encoding="utf-8",
    )
    (destination / "version.json").write_text(
        json.dumps({
            "project": "pawdividend",
            "parent_brand": PARENT_BRAND,
            "commit": os.environ.get("PAWDIVIDEND_COMMIT_SHA", "local-uncommitted"),
            "mode": "sandbox_simulated_only",
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    shutil.copy2(PROJECT_ROOT / "LICENSE", destination / "LICENSE")
    files = sorted(p for p in destination.rglob("*") if p.is_file())
    return {
        "file_count": len(files),
        "files": {str(p.relative_to(destination)): sha256(p) for p in files},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=PROJECT_ROOT / "dist")
    parser.add_argument("--static-preview", action="store_true",
                        help="Build a static design preview (adds the pawdividend-static-preview marker). "
                             "Never use this for deployment.")
    args = parser.parse_args()
    allowlist = build_runtime_allowlist()
    dist_info = build_dist(args.dist, static_preview=args.static_preview)
    manifest = {
        "schema": "pawdividend.runtime_release_manifest.v1",
        "project": "pawdividend",
        "parent_brand": PARENT_BRAND,
        "canonical_origin": CANONICAL_ORIGIN,
        "mode": "sandbox_simulated_only",
        "release_stage": "local-candidate; public deployment and competition submission blocked",
        "excluded_by_design": [
            "data/ (restricted competition archives and external datasets)",
            "artifacts/private/ (linkage manifests, splits, ONNX and LightGBM artifacts)",
            "notebooks/, reports/, research/, doc/ (publication only after approval)",
            "tests/, .github/ (not part of the running service)",
            "any .db/.sqlite workspace database, archive, checkpoint or environment file",
        ],
        "runtime_files": allowlist,
        "runtime_file_count": len(allowlist),
        "static_dist": {
            "file_count": dist_info["file_count"],
            "files": dist_info["files"],
        },
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"runtime allowlist: {len(allowlist)} files; static dist: {dist_info['file_count']} files")
    print(f"manifest -> {MANIFEST_OUT.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()

