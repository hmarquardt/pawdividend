# Private first-push runbook (`hmarquardt/pawdividend`)

**Not executed. No remote is configured in `~/aifurgood` and nothing has been pushed.** This runbook is the only sequence authorised once `doc/provenance-confirmation-checklist.md` is complete.

## Preconditions (all must be true)

1. All seven items in `doc/provenance-confirmation-checklist.md` are ticked and recorded in `doc/contributor-provenance.md`.
2. `python scripts/32_git_history_audit.py` reports `passed: true`.
3. `python scripts/31_verify_release_candidate.py` reports `passed: true`.
4. `python scripts/37_build_private_push_manifest.py` was run after the final commit; its output has `push_authorized: true` **only if you pass `--owner-approved`**.
5. On GitHub, the new repository `hmarquardt/pawdividend` is created **Private**, with no README, no licence and no `.gitignore` (empty).

## Steps

```bash
cd ~/aifurgood
# 1. confirm the working tree is clean and re-run the mandatory checks
 git status --short
git log --oneline -5
.venv/bin/python scripts/32_git_history_audit.py
.venv/bin/python scripts/31_verify_release_candidate.py

# 2. record the owner's approval in the manifest (no secrets)
.venv/bin/python scripts/37_build_private_push_manifest.py --owner-approved

# 3. connect the private remote and push the existing history (no force)
git remote add origin git@github.com:hmarquardt/pawdividend.git
git push -u origin main
git push origin --tags

# 4. verify privacy immediately
git remote -v
curl -s -o /dev/null -w '%{http_code}\n' https://github.com/hmarquardt/pawdividend
#   expected: 404 while the repository is private
```

## If the repository must be reverted

- Making the repository public is a separate decision (owner decision 2 in the Phase 2C packet). Do not change visibility as part of the push.
- To remove the pushed remote without losing local history: `git remote remove origin`.
- To delete the GitHub repository: Settings → Danger Zone → Delete this repository (requires typing the repository name).

## What is deliberately not in the push

`data/`, `artifacts/private/`, `.venv/`, `dist/`, `*.db`, `*.onnx`, `*.parquet`, `*.npy` and any `.env` are ignored by `.gitignore`; `scripts/32_git_history_audit.py` verifies no restricted identifier appears in tracked history.
