#!/usr/bin/env python3
"""Phase 6D — repeatable Kaggle dataset/notebook sync helper (owner-authorised credentials).

Thin wrapper around the official Kaggle CLI (v2.2.5). It never stores or prints credentials;
authentication is whatever the owner configured for the CLI (OAuth `kaggle auth login`,
`KAGGLE_API_TOKEN`, or `~/.kaggle/access_token`). Without credentials every remote action
exits cleanly with owner instructions.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KAGGLE = ROOT / ".venv" / "bin" / "kaggle"
DATASET_DIR = ROOT / "build" / "kaggle" / "pawdividend-care-runway-data"
KERNEL_DIR = ROOT / "build" / "kaggle" / "pawdividend-competition-notebook"
DEFAULT_OUT = ROOT / "artifacts" / "public" / "phase6d_kaggle_execution.json"
KERNEL_SLUG = "pawdividend-competition-notebook"
DATASET_SLUG = "pawdividend-care-runway-data"
SNAPSHOT_VERSION = "v1.1.0"
AUTH_HELP = (
    "Kaggle CLI is not authenticated. Owner action required:\n"
    "  1. Preferred OAuth: run `kaggle auth login` (interactive browser) in a terminal where the CLI is installed.\n"
    "  2. Or create an API token at https://www.kaggle.com/settings/api and either\n"
    "     export KAGGLE_API_TOKEN=<token>  (never commit it) or save it to ~/.kaggle/access_token.\n"
    "Then re-run this helper. No credential has been stored or printed by this script."
)


def _cli(*args: str, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run([str(KAGGLE), *args], capture_output=True, text=True, timeout=timeout)


def _state_path(args) -> Path:
    return Path(args.out)


def _load_state(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"phase": "6D", "generated_at_utc": datetime.now(timezone.utc).isoformat(), "actions": []}


def _save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, default=str) + "\n", encoding="utf-8")


def _record(state: dict, action: str, command: list[str], result: subprocess.CompletedProcess | None = None, **extra) -> None:
    entry = {"at_utc": datetime.now(timezone.utc).isoformat(), "action": action, "command": command}
    if result is not None:
        entry["returncode"] = result.returncode
        entry["stdout_tail"] = (result.stdout or "")[-1200:]
        entry["stderr_tail"] = (result.stderr or "")[-800:]
    entry.update(extra)
    state.setdefault("actions", []).append(entry)


def authenticated() -> tuple[bool, str]:
    result = _cli("datasets", "list", "-s", "pawdividend-care-runway", "--page-size", "1", timeout=90)
    text = ((result.stdout or "") + (result.stderr or "")).strip()
    if "Authentication required" in text:
        return False, "not authenticated"
    return result.returncode == 0, text[-300:]


def rewrite_slugs(username: str) -> None:
    """Rewrite dataset/kernel metadata ids for a different Kaggle username (staging only)."""
    for path in (DATASET_DIR / "dataset-metadata.json", KERNEL_DIR / "kernel-metadata.json"):
        if not path.is_file():
            continue
        meta = json.loads(path.read_text(encoding="utf-8"))
        if path.name == "dataset-metadata.json":
            meta["id"] = f"{username}/{DATASET_SLUG}"
        else:
            meta["id"] = f"{username}/{KERNEL_SLUG}"
            meta["dataset_sources"] = [f"{username}/{DATASET_SLUG}"]
        path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print("rewrote metadata id:", path.name, "->", meta["id"])


def prepare_scripts() -> int:
    for script in ("scripts/64_phase6d_build_dataset.py", "scripts/63_build_phase6d_notebook.py"):
        print("running", script)
        result = subprocess.run([sys.executable, str(ROOT / script)], check=False)
        if result.returncode != 0:
            return result.returncode
    return 0


def push_dataset(state: dict, path: Path, notes: str) -> int:
    metadata = json.loads((DATASET_DIR / "dataset-metadata.json").read_text(encoding="utf-8"))
    dataset_id = metadata["id"]
    probe = _cli("datasets", "files", dataset_id, timeout=120)
    command = (["datasets", "version", "-p", str(DATASET_DIR), "-m", notes, "--keep-tabular"]
               if probe.returncode == 0 else
               ["datasets", "create", "-p", str(DATASET_DIR), "--keep-tabular"])
    result = _cli(*command, timeout=3600)
    _record(state, "push_dataset", command, result, dataset_id=dataset_id, snapshot_version=SNAPSHOT_VERSION)
    _save_state(path, state)
    print((result.stdout or "")[-1200:], (result.stderr or "")[-600:])
    if result.returncode == 0:
        state["kaggle_dataset_id"] = dataset_id
        state["snapshot_version"] = SNAPSHOT_VERSION
        _save_state(path, state)
    return result.returncode


def push_kernel(state: dict, path: Path, no_run: bool, timeout: int, username: str) -> int:
    command = ["kernels", "push", "-p", str(KERNEL_DIR)]
    if timeout:
        command += ["--timeout", str(timeout)]
    if no_run:
        command += ["--no-run"]
    result = _cli(*command, timeout=max(180, timeout + 120) if timeout else 1800)
    kernel_url = f"https://www.kaggle.com/code/{username}/{KERNEL_SLUG}"
    _record(state, "push_kernel", command, result, kernel_url=kernel_url, ran=not no_run)
    _save_state(path, state)
    print((result.stdout or "")[-1200:], (result.stderr or "")[-600:])
    if result.returncode == 0:
        state["kernel_url"] = kernel_url
        state["last_push_ran"] = not no_run
        _save_state(path, state)
    return result.returncode


def kernel_status(state: dict, args) -> int:
    kernel = args.kernel or f"{args.kaggle_username}/{KERNEL_SLUG}"
    command = ["kernels", "status", kernel]
    result = _cli(*command, timeout=120)
    _record(state, "status", command, result, kernel=kernel)
    _save_state(_state_path(args), state)
    print((result.stdout or "") or (result.stderr or ""))
    return result.returncode


def wait_complete(state: dict, args, kernel: str, interval: int = 20, max_wait: int = 3 * 60 * 60) -> int:
    started = time.time()
    while time.time() - started < max_wait:
        result = _cli("kernels", "status", kernel, timeout=120)
        text = ((result.stdout or "") + (result.stderr or "")).strip()
        print(text.splitlines()[-1] if text else "(no status output)")
        lower = text.lower()
        if any(flag in lower for flag in ('"complete"', '"error"', '"cancel', '"failure"')):
            _record(state, "wait_complete", ["kernels", "status", kernel], result, kernel=kernel)
            _save_state(_state_path(args), state)
            return result.returncode
        time.sleep(interval)
    print("wait timed out; check status manually")
    return 1


def collect_outputs(state: dict, args, kernel: str) -> int:
    output_dir = ROOT / "build" / "kaggle" / "notebook-outputs"
    pull_dir = ROOT / "build" / "kaggle" / "notebook-pull"
    output_dir.mkdir(parents=True, exist_ok=True)
    pull_dir.mkdir(parents=True, exist_ok=True)
    result = _cli("kernels", "output", kernel, "-p", str(output_dir), "-o", timeout=900)
    _record(state, "kernels_output", ["kernels", "output", kernel, "-p", str(output_dir)], result, kernel=kernel)
    pulled = _cli("kernels", "pull", kernel, "-p", str(pull_dir), "-m", timeout=300)
    _record(state, "kernels_pull", ["kernels", "pull", kernel, "-p", str(pull_dir), "-m"], pulled, kernel=kernel)
    logs = _cli("kernels", "logs", kernel, timeout=300)
    (output_dir / "kaggle_execution_logs.txt").write_text(logs.stdout or logs.stderr or "", encoding="utf-8")
    _record(state, "kernels_logs", ["kernels", "logs", kernel], logs, kernel=kernel)
    _save_state(_state_path(args), state)
    print((result.stdout or "")[-800:], (result.stderr or "")[-400:])
    return result.returncode


def record_manual(args, state: dict, path: Path) -> None:
    if args.record_url:
        state["kernel_url"] = args.record_url
    if args.record_version:
        state["executed_version_identifier"] = args.record_version
    if args.record_status:
        state["execution_status"] = args.record_status
    if args.record_environment:
        state["execution_environment"] = args.record_environment
    if args.record_runtime_seconds:
        state["execution_runtime_seconds"] = args.record_runtime_seconds
    if args.notes:
        state["notes"] = args.notes
    state["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
    _save_state(path, state)
    print("recorded:", {k: state.get(k) for k in ("kernel_url", "executed_version_identifier", "execution_status") if state.get(k)})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kaggle-username", default="hmarquardt")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check-auth", action="store_true")
    parser.add_argument("--prepare", action="store_true", help="rebuild dataset snapshot and clean notebook")
    parser.add_argument("--rewrite-slugs", metavar="USERNAME", default=None)
    parser.add_argument("--push-dataset", action="store_true")
    parser.add_argument("--dataset-version-notes", default=None)
    parser.add_argument("--push-kernel", action="store_true")
    parser.add_argument("--no-run", action="store_true")
    parser.add_argument("--timeout", type=int, default=0)
    parser.add_argument("--wait", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--kernel", default=None)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--record-url", default=None)
    parser.add_argument("--record-version", default=None)
    parser.add_argument("--record-status", default=None)
    parser.add_argument("--record-environment", default=None)
    parser.add_argument("--record-runtime-seconds", default=None)
    parser.add_argument("--notes", default=None)
    args = parser.parse_args()
    path = _state_path(args)
    state = _load_state(path)

    if args.prepare:
        return prepare_scripts()
    if args.rewrite_slugs:
        rewrite_slugs(args.rewrite_slugs)
        return 0
    if args.record_url or args.record_version or args.record_status or args.notes:
        record_manual(args, state, path)
        return 0

    ok, detail = authenticated()
    if args.check_auth:
        print("authenticated" if ok else AUTH_HELP)
        print("detail:", detail)
        return 0 if ok else 1
    remote_actions = args.push_dataset or args.push_kernel or args.status or args.collect or args.wait
    if remote_actions and not ok:
        print(AUTH_HELP)
        print("detail:", detail)
        _record(state, "auth_check_failed", ["auth"], detail=detail)
        _save_state(path, state)
        return 2

    kernel = args.kernel or f"{args.kaggle_username}/{KERNEL_SLUG}"
    if args.push_dataset:
        notes = args.dataset_version_notes or f"Snapshot {SNAPSHOT_VERSION}: checksum-verified public shelter data, compact model and aggregate evidence"
        code = push_dataset(state, path, notes)
        if code != 0:
            return code
    if args.push_kernel:
        code = push_kernel(state, path, args.no_run, args.timeout, args.kaggle_username)
        if code != 0:
            return code
    if args.wait:
        code = wait_complete(state, args, kernel)
        if code != 0 and not args.status and not args.collect:
            return code
    if args.status:
        kernel_status(state, args)
    if args.collect:
        return collect_outputs(state, args, kernel)
    if not remote_actions:
        print("No remote action requested. Use --check-auth, --prepare, --push-dataset, --push-kernel, --wait, --status, --collect or --record-*.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
