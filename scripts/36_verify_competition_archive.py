"""Verify the official competition documentation archive and record a manifest.

Sources accepted, in order of preference:
  1. research/competition-official/official-*.html saved by the owner from a signed-in session.
  2. research/competition-official/kaggle-competition-pages-*.json saved through the
     authenticated Kaggle API (competition pages endpoint) — Phase 6F.
Writes research/competition-official/archive_manifest.json with SHA-256 hashes and the
required phrases found or missing per page, and exits non-zero when anything is missing.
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
API_SNAPSHOT = ARCHIVE / "kaggle-competition-pages-2026-12-18.json"

REQUIRED_PAGES = {
    "official-overview.html": ["submission", "deadline"],
    "official-submission-requirements.html": ["writeup", "notebook", "video"],
    "official-data.html": ["data"],
    "official-rules.html": ["eligib", "team"],
    "official-evaluation.html": ["criteria"],
}
# Required phrases when the page text comes from the Kaggle API snapshot (the official
# Evaluation page uses the words "rubric", "Weight" and "Eligibility" rather than "criteria").
API_REQUIRED_PHRASES = {
    "official-overview.html": ["submission", "deadline"],
    "official-submission-requirements.html": ["writeup", "notebook", "video"],
    "official-data.html": ["data"],
    "official-rules.html": ["eligib", "team"],
    "official-evaluation.html": ["rubric", "weight", "eligibility"],
}

# Maps the saved official HTML page to the Kaggle API page names in the JSON snapshot.
API_PAGE_MAP = {
    "official-overview.html": ["Description", "Timeline"],
    "official-submission-requirements.html": ["Submission Requirements"],
    "official-data.html": ["data-description"],
    "official-rules.html": ["rules"],
    "official-evaluation.html": ["Evaluation"],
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
    api_pages: dict[str, str] = {}
    if API_SNAPSHOT.exists():
        snapshot = json.loads(API_SNAPSHOT.read_text(encoding="utf-8"))
        api_pages = {p["name"]: p.get("content", "") for p in snapshot.get("pages", [])}
        manifest["api_snapshot"] = {
            "file": API_SNAPSHOT.name,
            "sha256": hashlib.sha256(API_SNAPSHOT.read_bytes()).hexdigest(),
            "bytes": API_SNAPSHOT.stat().st_size,
            "retrieved_at_utc": snapshot.get("retrieved_at_utc"),
            "competition": snapshot.get("competition"),
            "pages": sorted(api_pages),
        }
    for name, phrases in REQUIRED_PAGES.items():
        path = ARCHIVE / name
        if path.exists():
            raw = path.read_bytes()
            text = visible_text(raw.decode("utf-8", errors="replace")).lower()
            found = {p: (p in text) for p in phrases}
            manifest["pages"][name] = {
                "present": True,
                "source": path.name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
                "visible_characters": len(text),
                "required_phrases": found,
            }
        elif all(p in api_pages for p in API_PAGE_MAP[name]):
            text = "\n".join(api_pages[p] for p in API_PAGE_MAP[name]).lower()
            phrases = API_REQUIRED_PHRASES.get(name, phrases)
            found = {p: (p in text) for p in phrases}
            manifest["pages"][name] = {
                "present": True,
                "source": f"{API_SNAPSHOT.name} -> {', '.join(API_PAGE_MAP[name])}",
                "bytes": sum(len(api_pages[p].encode("utf-8")) for p in API_PAGE_MAP[name]),
                "visible_characters": len(text),
                "required_phrases": found,
            }
        else:
            manifest["pages"][name] = {"present": False, "required_phrases": phrases}
            manifest["complete"] = False
            continue
        if not all(manifest["pages"][name]["required_phrases"].values()):
            manifest["complete"] = False
    MANIFEST.write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))
    print("ARCHIVE COMPLETE" if manifest["complete"] else "ARCHIVE INCOMPLETE — owner must save the official pages")
    return 0 if manifest["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
