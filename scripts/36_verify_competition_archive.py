"""Verify the official competition documentation archive and record a manifest.

Reads research/competition-official/official-*.html saved by the owner from a
signed-in Kaggle session. Writes research/competition-official/archive_manifest.json
with SHA-256 hashes and a list of required phrases found or missing per page.
Exits non-zero (but still writes the manifest) when anything is missing.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ARCHIVE = Path("research/competition-official")
MANIFEST = ARCHIVE / "archive_manifest.json"

REQUIRED_PAGES = {
    "official-overview.html": ["submission", "deadline"],
    "official-submission-requirements.html": ["writeup", "notebook", "video"],
    "official-data.html": ["data"],
    "official-rules.html": ["eligib", "team"],
    "official-evaluation.html": ["criteria"],
}


def visible_text(html: str) -> str:
    html = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    html = re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"&nbsp;?", " ", text)
    return re.sub(r"\s+", " ", text)


def main() -> int:
    manifest: dict = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "archive_dir": str(ARCHIVE),
        "pages": {},
        "complete": True,
    }
    for name, phrases in REQUIRED_PAGES.items():
        path = ARCHIVE / name
        if not path.exists():
            manifest["pages"][name] = {"present": False, "required_phrases": phrases}
            manifest["complete"] = False
            continue
        raw = path.read_bytes()
        text = visible_text(raw.decode("utf-8", errors="replace")).lower()
        found = {p: (p in text) for p in phrases}
        manifest["pages"][name] = {
            "present": True,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw),
            "visible_characters": len(text),
            "required_phrases": found,
        }
        if not all(found.values()):
            manifest["complete"] = False
    MANIFEST.write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))
    print("ARCHIVE COMPLETE" if manifest["complete"] else "ARCHIVE INCOMPLETE — owner must save the official pages")
    return 0 if manifest["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
