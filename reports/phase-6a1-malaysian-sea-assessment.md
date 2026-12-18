# Phase 6A.1 — Malaysian and Southeast Asian data assessment

**Status:** assessment only; no Malaysian or Southeast Asian public historical animal-level dataset was acquired. No PetFinder.my website, app or API was queried.

## 1. Search outcome

| Search / source | Result |
|---|---|
| PawsitivID “Open Pet Data” directory (635 open pet datasets/APIs) | **No Malaysia or Singapore entries**; Thailand, Indonesia and Philippines appear only in a cross-country owned/street/shelter population-estimate dataset (not animal-level intake/outcome) |
| National open-data portals / web searches for Malaysia, Singapore, Thailand, Indonesia, Vietnam, Philippines animal shelter intake/outcome microdata | No public historical animal-level shelter intake/outcome dataset located |
| Taiwan Animal Adoption (data.gov.tw 85903) | East Asia, not Southeast Asia; active adoption-listing snapshot with posting/open/close dates — not historical intake/outcome with competing exits; excluded |
| Existing PetFinder.my Adoption Prediction archive (local restricted) | Available locally only; restricted competition terms; assessed below |

**Conclusion:** there is **no locally acquirable Malaysian/Southeast Asian historical animal-level shelter dataset** for care-runway validation. Any claim of Malaysian model validity would be unsupported; Phase 6B must present multi-shelter US evidence as **external, transportability-limited** prior evidence, not Malaysian validation.

## 2. Does the restricted PetFinder.my Adoption Prediction archive support an interval-censored adoption-time model?

**Assessment: partially — grouped/interval-censored listing-outcome modeling only, not care-runway duration.** Reproducible local-only analysis: `scripts/55_phase6a1_malaysian_archive_feasibility.py` → aggregate-only `artifacts/public/phase6a1_malaysian_archive_feasibility.json` (no row-level restricted data, no IDs/names/descriptions, **no model weights saved**).

| Property | Finding |
|---|---|
| Records / columns | 14,993 listings; pre-outcome listing attributes (type, age, breed, sex, colours, size, fur, vaccination/deworming/sterilized, health, quantity, fee, state, video/photo counts); no dates; no outcome timestamps |
| Target definition | `AdoptionSpeed` ordinal 0–4: 0 same day; 1 1–7 days; 2 8–30 days; 3 31–90 days; **4 >100 days / no adoption (right-censored at 100 days)**; 91–100-day gap not separately defined |
| Grouped holdout | Existing frozen split: dev 11,988 / holdout 3,005; RescuerID overlap train↔holdout = **0**; RescuerID never used as feature |
| Grouped-time model (fixed, one holdout evaluation, untuned) | 5-class interval model (LightGBM): holdout QWK argmax **0.2927** (majority baseline 0.0000); Class-4 AUROC **0.7568**, Class-4 Brier **0.1669**; multiclass log-loss 1.3902; mean absolute interval error 1.0156 |
| What is supported | A discrete **grouped-time/interval-censored** model over the five listing-adoption windows is feasible from pre-outcome listing features |
| What is NOT supported | Exact adoption times; continuous duration; **total time in care** (no intake/pre-listing time); competing outcomes (transfer, return, euthanasia, death); follow-up after >100 days; Malaysian shelter/rescuer generalization; public deployment or weight redistribution (competition terms restrict data and derivative weights) |

**Do not equate time from listing to adoption with total time in care.** The PetFinder archive is a *listing-level* Malaysian dataset (published listings and reported adoption speed), not a shelter intake→outcome stay table; pre-listing shelter time, non-listed animals, transfers and medical outcomes are unobserved. It can inform a Malaysian listing-context research question only locally and under the restricted terms — **it cannot validate the care-runway model for Phase 6B and must not be shipped or used to train deployable weights**.

## 3. Implications for Phase 6B

1. **Air-gap the restricted archive** from the Phase 6B deployable model; no PetFinder-derived weights, embeddings or data in the application or public artifacts.
2. **Do not claim Malaysian validation**; label any Phase 6B care-runway output as a planning estimate informed by US multi-shelter public data with explicit transportability limits.
3. Seek a **Malaysian partner pilot** for local data/consent before any local calibration claim; until then use wide uncertainty, operator editability, and non-Malaysian disclaimers.
4. If a Malaysian listing-time model is ever pursued, treat it as a separate **restricted local research track** with grouped-time intervals and explicit right-censoring, never as care-runway duration.
