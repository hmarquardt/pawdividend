# Cross-Dataset Linkage Investigation Report (Workstream 4 / EXP-007-linkage)

**Evidence classification:** Observed image hashes, derived MobileNetV3 cosine similarities, and statistical association models on local competition datasets (`petfinder-adoption-prediction` × `petfinder-pawpularity-score`).  
**Privacy constraint:** Row-level pairs remain strictly in private `artifacts/private/cross_dataset_linkage_manifest.parquet`; only aggregate statistics are reported below.

---

## 1. Multi-Signal Match Verification & Confidence Stratification

Although Adoption `PetID` (9-char hex) and Pawpularity `Id` (32-char hex) share **`0` exact IDs**, exhaustive matching across all `9,912` Pawpularity train images and `72,776` Adoption images (`train_images` + `test_images`) within `dhash <= 6` or exact SHA-256 yielded **`2,247` candidate pairs**:

| Confidence Tier | Definition | Pair Count | Share | Validation Check |
|---|---|---:|---:|---|
| **Tier 1 (Exact SHA-256)** | Exact byte-identical SHA-256 hash | **97** | 4.3% | `100.0%` MobileNetV3 cosine $\ge 0.90$ |
| **Tier 2 (High-Conf Near-Exact)** | `dhash <= 2`, `phash <= 4`, cosine $\ge 0.90$ | **2,076** | 92.4% | `100.0%` MobileNetV3 cosine $\ge 0.90$ |
| **Tier 3 (Broad Validated)** | `dhash <= 4` & (`phash <= 6` or cosine $\ge 0.85$) | **34** | 1.5% | Validated perceptual variants |
| **Tier 4 (Borderline Rejected)** | Remaining `dhash <= 6` pairs | **40** | 1.8% | Excluded from diagnostic cohorts |
| **Total Validated (Tiers 1–3)** | — | **2,207** | **98.2%** | `100.0%` aspect ratio diff $\le 0.05$; median cosine **`0.9866`** (`p05 = 0.9527`) |

- **Partition & photo-slot composition (`Tiers 1–3`):** `1,761` pairs match Adoption `train` (`1,691` unique train pets) and `446` pairs match Adoption `test` (`435` unique test pets); `95.92%` are primary `-1.jpg` profile photos; `Group` vs. `Quantity > 1` agrees on `83.37%` of pairs.
- **Threshold sensitivity (`dhash == 0` -> `<= 6`):** At `dhash == 0`, `1,608` Pawpularity images match (`99.88%` cosine $\ge 0.90$); at `dhash <= 2`, `2,076` match (`99.82%` cosine $\ge 0.90$); moving from `dhash <= 4` (`2,101` Pawpularity images) to `dhash <= 6` adds only `14` Pawpularity images (`2,115`) while dropping `cosine >= 0.90` from `99.64%` to `98.22%`.

---

## 2. Multiplicity, Reused Photos & Conflicting Records

Because identical photos are occasionally reused across multiple PetFinder listings:
- **`72` Pawpularity images** matched `>1` Adoption `PetID` (`1-to-many`): among those, `19` had conflicting `Breed1`, `29` had conflicting `RescuerID`, and `18` had conflicting `AdoptionSpeed`.
- **`51` Adoption `PetID`s** matched `>1` Pawpularity image (`many-to-1`, e.g., multiple photos of the same pet).
- **Resolution:** All `1-to-many` and `many-to-1` pairs were strictly excluded when constructing the clean `1-to-1` diagnostic cohorts (**Cohort A**: Tiers 1–2, `n=1,547` across `828` rescuers; **Cohort B**: Tiers 1–3, `n=1,569` across `836` rescuers), and ALL `2,115` overlapping Pawpularity images (`21.34%` of Pawpularity train) were quarantined out of transfer-safe Pawpularity training in [pawpularity_splits.parquet](file:///Users/hmarquardt/aifurgood/artifacts/private/splits/pawpularity_splits.parquet).

---

## 3. Selection Bias: Linked Cohort vs. Source Populations

Cohort B is **not** a random sample of Adoption `train`:
- **Substantially slower `AdoptionSpeed`:** Linked listings average `AdoptionSpeed = 2.915` (`43.85%` Class 4 `>100d`) vs. `2.516` (`27.99%` Class 4) in full Adoption train (`SMD = +0.3455`, Mann-Whitney $p = 8.4 \times 10^{-38}$).
- **Slightly older & slightly higher Pawpularity:** Mean age `11.69m` vs. `10.45m` (`SMD = +0.065`, $p = 1.6 \times 10^{-4}$); mean Pawpularity `39.09` vs. `38.04` (`SMD = +0.051`, $p = 2.8 \times 10^{-4}$); slightly lower Selangor share (`54.75%` vs. `58.12%`, $p = 0.010$).
- **Likely mechanism:** Longer-stay or un-adopted listings from the earlier PetFinder Adoption snapshot remained active on the platform when the later Pawpularity sample was collected.

---

## 4. Observed Pawpularity vs. AdoptionSpeed Association (`Cohort A` & `Cohort B`)

| Cohort | $n$ (Rescuers) | Unadjusted Spearman $\rho$ [95% Cluster CI] | Class-4 Adjusted Logit OR / +1 SD [95% Cluster CI] | Ordinal Logit OR (Slower) / +1 SD | Discrete Hazard OR (Faster) / +1 SD |
|---|---:|---:|---:|---:|---:|
| **Cohort A (Tiers 1–2)** | 1,547 (828) | **-0.0957** [-0.1597, -0.0354] ($p=1.63\times 10^{-4}$) | **0.7609** [0.6690, 0.8456] ($p=8.31\times 10^{-6}$) | **0.8300** ($p=1.01\times 10^{-4}$) | **1.1993** ($p=2.18\times 10^{-4}$) |
| **Cohort B (Tiers 1–3)** | 1,569 (836) | **-0.0933** [-0.1614, -0.0333] ($p=2.16\times 10^{-4}$) | **0.7645** [0.6846, 0.8546] ($p=1.07\times 10^{-5}$) | **0.8336** ($p=1.31\times 10^{-4}$) | **1.1939** ($p=3.32\times 10^{-4}$) |

*Controls in all adjusted models:* `Type` (Dog/Cat), `log1p(Age)`, `is_mixed_breed`, `is_selangor_kl`, `Quantity > 1`, `log1p(PhotoAmt)`, `Fee > 0`, `Sterilized == 1`, `Vaccinated == 1`, with `RescuerID`-cluster-robust SEs / cluster bootstrap.

### Validated Interpretation & Limitations
1. **Statistically consistent negative delay association:** Within the clean matched `1-to-1` cohort, a +1 SD (~21-point) increase in observed `Pawpularity` is associated with ~**24% lower odds of remaining unadopted after 100 days** (`OR = 0.76`) and ~**20% higher discrete-time adoption hazard** (`OR = 1.19–1.20`), robust across Cohort A and Cohort B and net of observable pet/listing confounders.
2. **No causal claims permitted:** Temporal precedence between the Adoption listing snapshot and the Pawpularity score measurement is unobserved (faster/slower listing exposure or unmeasured breed/cuteness appeal could drive both), selection bias strongly favors slower-adopting listings (`43.85%` Class 4), and `Pawpularity` is a normalized platform photo-view metric—not donor conversion.
