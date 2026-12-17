"""Build the Phase 2D private-push manifest (lists tracked files and hashes).

Always records `push_authorized: false` unless `--owner-approved` is passed,
which should only be done after the seven provenance confirmations are recorded.
Never pushes, never contacts a remote.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("artifacts/public/phase2d_private_push_manifest.json")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner-approved", action="store_true")
    args = ap.parse_args()
    own = OUT.as_posix()
    files = [f for f in git("ls-files").splitlines() if f and f != own]
    entries = []
    for f in files:
        raw = Path(f).read_bytes()
        entries.append({"path": f, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
    manifest = {
        "schema": "pawdividend.private_push_manifest.v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "repository": "hmarquardt/pawdividend (private)",
        "branch": "main",
        # The commit hash is intentionally omitted: writing it into a tracked file
        # would make every commit leave the manifest dirty. HEAD is whatever the
        # latest commit is; re-run with --owner-approved at push time.
        "tag": git("describe", "--tags", "--abbrev=0") if git("tag") else None,
        "remotes_configured": [r for r in git("remote").splitlines() if r],
        "push_authorized": bool(args.owner_approved),
        "authorization_note": (
            "Owner approved the seven provenance confirmations." if args.owner_approved
            else "NOT AUTHORIZED. Requires doc/provenance-confirmation-checklist.md items 1-7."
        ),
        "file_count": len(entries),
        "total_bytes": sum(e["bytes"] for e in entries),
        "files": entries,
    }
    OUT.write_text(json.dumps(manifest, indent=1))
    print(f"{OUT}: files={manifest['file_count']} bytes={manifest['total_bytes']} authorized={manifest['push_authorized']}")


if __name__ == "__main__":
    main()
