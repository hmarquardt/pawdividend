# Provenance confirmation checklist (owner approval required before publication)

**Proposed copyright holder:** Hank Marquardt  
**Publishing identity:** Elastic Banana  
**Repository:** `hmarquardt/pawdividend` — **private** for the first push  
**Status:** all seven items are **open**. Nothing may be published until every box is ticked and the dated entry is added to `doc/contributor-provenance.md`.

Tick each box only if the statement is true. If any answer is "no" or "not sure", stop and record why in the notes column.

| # | Confirm that… | Why it matters | Decision |
|---|---|---|---|
| 1 | **Hank Marquardt** is the copyright holder to be named in `LICENSE` (MIT) and `LICENSE-DOCS` (CC BY 4.0), with **Elastic Banana** as publishing identity | Ownership is a legal fact only you can state | ☐ yes ☐ no |
| 2 | You hold, or have been assigned, the rights to every file in `doc/release-allowlist.md` (51 runtime files, docs, tests, scripts, generated portraits) | You are granting MIT/CC BY to the public | ☐ yes ☐ no |
| 3 | No external collaborator, employer or contractor holds rights in the allowlisted files; note any jurisdiction-specific rule about AI-assisted work you want recorded | Unknown to the repository | ☐ yes ☐ no |
| 4 | The split **MIT for code + CC BY 4.0 for documentation**, with the competition-data and restricted-weight exclusions in `LICENSE`, `LICENSE-DOCS` and `THIRD_PARTY_NOTICES.md`, is approved as written | Licence choice belongs to you | ☐ yes ☐ no |
| 5 | You hold no PetFinder.my competition derivative weights or embeddings that would need separate permission before release; the repository excludes them all | Competition contract knowledge is yours | ☐ yes ☐ no |
| 6 | The name **PawDividend**, the Elastic Banana brand, and the domain `pawdividend.elasticbanana.com` may be used in the public repository and demo | Brand decision | ☐ yes ☐ no |
| 7 | The research notebooks and `artifacts/public/` aggregate evidence files may be published alongside the code | Research disclosure decision | ☐ yes ☐ no |

## What stays excluded regardless of these answers

- PetFinder.my competition data, identifiers, images, text, embeddings and anything trained on them.
- ImageNet-derived ONNX weights and LightGBM checkpoints under `artifacts/private/`.
- Third-party datasets (City of Austin, Karlan–List) and third-party packages.
- Elastic Banana internal material: skills, publishing registry, agent instructions.

## Recording approval

When all seven are ticked, append this line to `doc/contributor-provenance.md` (no secrets):

```
YYYY-MM-DD — Owner confirmed: copyright holder Hank Marquardt; rights over allowlist files; licence split MIT/CC BY 4.0 approved; competition exclusions acknowledged; name/brand/domain and public research artifacts approved. Signed: <initials>.
```

Then run the private-push runbook: `doc/private-push-runbook.md`.
