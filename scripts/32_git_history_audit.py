"""Audit the PawDividend Git history/staging area for forbidden content (read-only)."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from aifurgood.config import ARTIFACTS_PUBLIC_DIR
from aifurgood.governance import utc_now_iso

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PATH_PARTS = ("data/", "artifacts/private/", ".venv/", "__pycache__/")
FORBIDDEN_SUFFIXES = (".db", ".sqlite", ".onnx", ".pkl", ".npy", ".parquet", ".dta", ".pt", ".pth", ".zip", ".env")
SECRET_PATTERNS = (
    re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return result.stdout


def main() -> None:
    files = [f for f in git("ls-files", "--cached", "--others", "--exclude-standard").splitlines() if f]
    commits = [c for c in git("log", "--oneline").splitlines() if c]
    ignored_ok = {}
    for path in ("data/", "artifacts/private/", ".venv/", "dist/"):
        ignored_ok[path] = git("check-ignore", "-q", path) == "" and subprocess.run(
            ["git", "check-ignore", "-q", path], cwd=ROOT
        ).returncode == 0
    findings = []
    for rel in files:
        if any(rel.startswith(part) for part in FORBIDDEN_PATH_PARTS):
            findings.append({"path": rel, "issue": "forbidden path tracked or stageable"})
        if rel.lower().endswith(FORBIDDEN_SUFFIXES):
            findings.append({"path": rel, "issue": "forbidden suffix"})
        path = ROOT / rel
        if path.is_file() and path.stat().st_size < 3_000_000 and path.suffix.lower() in {
            ".py", ".md", ".json", ".txt", ".yml", ".yaml", ".toml", ".js", ".html", ".css", ".ipynb"
        }:
            blob = path.read_bytes()
            for pattern in SECRET_PATTERNS:
                if pattern.search(blob):
                    findings.append({"path": rel, "issue": "secret pattern"})
    payload = {
        "generated_utc": utc_now_iso(),
        "branch": git("branch", "--show-current").strip(),
        "commit_count": len(commits),
        "commits": commits[:20],
        "tracked_or_stageable_files": len(files),
        "ignored_paths": ignored_ok,
        "findings": findings,
        "passed": not findings,
    }
    ARTIFACTS_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS_PUBLIC_DIR / "phase2c_git_history_audit.json").write_text(json.dumps(payload, indent=2))
    print(json.dumps(payload, indent=2)[:2500])
    if findings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
