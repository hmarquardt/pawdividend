"""Verify that the live deployment matches a repository revision and that later
commits are documentation/evidence only.

Fetches https://pawdividend.elasticbanana.com/version.json, confirms the deployed
commit exists locally and is an ancestor of HEAD, then asserts that nothing in the
runtime release allowlist changed between the deployed commit and the working tree.
Writes artifacts/public/phase3_revision_state.json.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "artifacts" / "public" / "phase2c_runtime_release_manifest.json"
OUT = ROOT / "artifacts" / "public" / "phase3_revision_state.json"


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="https://pawdividend.elasticbanana.com")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    request = urllib.request.Request(
        args.base_url.rstrip("/") + "/version.json",
        headers={"User-Agent": "pawdividend-revision-check/1.0", "Cache-Control": "no-cache"},
    )
    with urllib.request.urlopen(request, timeout=30) as resp:
        version = json.load(resp)
    deployed = version.get("commit", "")
    head = git("rev-parse", "HEAD").strip()
    runtime_files = {entry["path"] for entry in json.loads(MANIFEST.read_text())["runtime_files"]}
    checks: list[dict] = []

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "passed": bool(ok), "detail": detail})

    check("live /version.json is sandbox-only", version.get("mode") == "sandbox_simulated_only", version)
    exists = bool(deployed) and git("cat-file", "-t", deployed).strip() == "commit" if deployed else False
    check("deployed commit exists in local git", exists, {"deployed": deployed})
    ancestor = exists and subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", deployed, head]).returncode == 0
    check("deployed commit is an ancestor of HEAD", ancestor, {"deployed": deployed, "head": head})

    commits: list[dict] = []
    changed_since: set[str] = set()
    if ancestor:
        log = git("log", "--format=%H%x09%s", f"{deployed}..HEAD").strip()
        for line in log.splitlines():
            sha, _, subject = line.partition("\t")
            files = [f for f in git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines() if f]
            commits.append({"commit": sha, "subject": subject, "files": files})
        changed_since = {f for f in git("diff", "--name-only", deployed, head).splitlines() if f}
    runtime_changed = sorted(changed_since & runtime_files)
    check("no runtime-allowlist file changed after the deployed commit", not runtime_changed, {"runtime_changed": runtime_changed, "commits_since_deploy": len(commits)})
    working = [ln for ln in git("status", "--porcelain").splitlines() if ln.strip()]
    dirty_runtime = [ln for ln in working if ln[3:].strip() in runtime_files]
    check("no uncommitted runtime-allowlist changes", not dirty_runtime, {"dirty_runtime": dirty_runtime})
    docs_only = all(not (set(c["files"]) & runtime_files) for c in commits)
    check("every commit since the deploy is documentation/evidence/scripting only", docs_only, {"commits": [{"commit": c["commit"][:8], "subject": c["subject"]} for c in commits]})

    passed = sum(1 for c in checks if c["passed"])
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "deployed_code_revision": deployed,
        "repository_head": head,
        "commits_after_deployed_revision": commits,
        "runtime_files_changed_since_deploy": runtime_changed,
        "runtime_file_count": len(runtime_files),
        "checks_passed": passed, "checks_total": len(checks), "checks": checks,
        "statement": (
            f"Deployed code revision {deployed[:8]} is an ancestor of HEAD {head[:8]}; "
            f"{len(commits)} later commit(s) touch documentation/evidence only; no runtime allowlist file changed since deploy."
            if not runtime_changed else "RUNTIME FILES CHANGED SINCE DEPLOY - redeploy required."
        ),
    }
    Path(args.out).write_text(json.dumps(payload, indent=1))
    print(payload["statement"])
    print(f"{passed}/{len(checks)} checks passed -> {args.out}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
