# Austin Animal Center External Survival Validation Report (EXP-004)

**Evidence classification:** Observed historical municipal shelter records (`data/external/austin_animal_center/`, `2013-10-01` to `2025-05-05`, **Public Domain**).  
**Scope note:** Municipal US open-admission shelter outcomes are used strictly as an independent continuous-time survival and competing-risks benchmark; they are **NOT** equivalent to Malaysian online adoption listings.

---

## 1. Chronological Intake-to-Outcome Episode Audit

Joining raw intake (`173,812` rows) and outcome (`173,775` rows) tables naively on `animal_id` fails because `13,487` animals have repeat intakes and `13,507` have repeat outcomes. Chronological interval pairing ($t(I_j) \le t(O) \le t(I_{j+1})$) produced:

| Audit Metric | Count | Handling |
|---|---:|---|
| Total intake episodes constructed | **173,812** | All intakes anchored chronologically |
| Clean closed paired episodes | **172,143** | Earliest subsequent outcome in `[t(I_j), t(I_{j+1})]` |
| Open stays right-censored at cutoff (`2025-05-05`) | **1,585** | Retained as `Right_Censored` in CIF survival |
| Unclosed intakes before re-intake (`no intermediate outcome`) | **84** | Excluded from clean survival cohort |
| Left-truncated outcomes before first recorded intake | **714** | Excluded (`pre-2013-10-01` intakes) |
| Ambiguous multi-outcome intervals (`>1` outcome before next intake) | **104** | Earliest outcome selected; logged in audit |
| Outcomes with no matching `animal_id` in intakes | **815** | Excluded (`pre-window` intakes) |
| **Clean Dog + Cat episodes analyzed** | **163,853** | `94,561` Dogs + `69,292` Cats (`9` unparsed ages) |

Competing exits among `163,853` Dog+Cat episodes: **Adoption** `82,596` (`50.4%`), **Transfer** `46,643` (`28.5%`), **Return to Owner** `26,672` (`16.3%`), **Euthanasia/Died/Disposal** `6,318` (`3.9%`), **Right-Censored** `1,490` (`0.9%`), **Other** `134` (`0.1%`).

---

## 2. Aalen-Johansen Competing-Risks Cumulative Incidence (`Observed`)

| Cohort | $n$ | Day-7 Adoption | Day-30 Adoption | Day-90 Adoption | Day-100 Adoption | Day-30 Transfer | Day-30 RTO | Day-30 Euth/Died |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **All Dog + Cat** | 163,853 | 18.41% | **33.45%** | 46.61% | 47.31% | 26.55% | 16.11% | 3.55% |
| **Dog** | 94,561 | 22.21% | **37.09%** | 46.04% | 46.57% | 19.46% | 24.69% | 2.50% |
| **Cat** | 69,292 | 13.22% | **28.48%** | 47.39% | 48.31% | 36.22% | 4.38% | 4.97% |
| **Age 0–3m** | 56,213 | 19.35% | **34.05%** | 55.94% | 56.82% | 33.54% | 1.76% | 3.38% |
| **Age 4–12m** | 45,253 | 25.53% | **43.43%** | 51.61% | 52.12% | 25.44% | 15.09% | 2.13% |
| **Age 13–36m** | 34,215 | 14.33% | **29.13%** | 38.80% | 39.54% | 23.00% | 24.60% | 3.75% |
| **Age > 84m (Senior)** | 10,912 | 7.44% | **17.40%** | 25.01% | 25.54% | 18.49% | 38.73% | 8.62% |
| **Condition: Normal** | 140,737 | 20.82% | **36.94%** | 49.76% | 50.42% | 24.46% | 17.28% | 1.69% |
| **Condition: Injured** | 9,333 | 4.16% | **14.77%** | 28.69% | 29.63% | 26.70% | 12.91% | **20.59%** |
| **Condition: Sick** | 6,039 | 4.87% | **15.13%** | 26.94% | 27.34% | 40.32% | 6.56% | **18.40%** |

---

## 3. Temporal Holdout Prediction (`2013–2022` Dev vs. `2023–2025` Unseen Animals)

| Target | Model | Holdout Split | $n$ | Base Rate | AUROC [95% Cluster CI] | PR-AUC | Brier |
|---|---|---|---:|---:|---:|---:|---:|
| **Adopted $\le$ 30d** | Logistic Regression | All 2023–2025 | 22,533 | 0.3532 | 0.6866 [0.6795, 0.6934] | 0.5080 | 0.2062 |
| **Adopted $\le$ 30d** | LightGBM | All 2023–2025 | 22,533 | 0.3532 | 0.8130 [0.8077, 0.8185] | 0.6754 | 0.1676 |
| **Adopted $\le$ 30d** | LightGBM | **Unseen Animals Only** | 21,785 | 0.3555 | **0.8149** [0.8093, 0.8203] | **0.6788** | **0.1673** |
| **Adopted $\le$ 90d** | Logistic Regression | All 2023–2025 | 22,533 | 0.5673 | 0.7590 [0.7525, 0.7654] | 0.7697 | 0.2053 |
| **Adopted $\le$ 90d** | LightGBM | **Unseen Animals Only** | 21,785 | 0.5727 | **0.8077** [0.8017, 0.8136] | **0.8372** | **0.1838** |

---

## 4. Cross-Population Comparison & Limitations

- **Concordant risk patterns:** Older age (`17.4%` 30d adoption for `>84m` vs. `34.0%–43.4%` for `<12m`) and medical injury/sickness (`14.8%–15.1%` 30d adoption and `18.4%–20.6%` mortality vs. `36.9%` / `1.7%` for `Normal`) strongly delay or block adoption in **both** Austin and PetFinder Malaysia.
- **Divergent mechanisms (why Austin cannot replace Malaysian data):**
  1. **Competing municipal exits:** `44.8%` of Austin exits are Transfers (`28.5%`) or Return-to-Owner (`16.3%`)—processes unobserved in PetFinder's `AdoptionSpeed`. Specifically, Austin dogs have higher 30d adoption (`37.1%` vs. Cats `28.5%`) partly because neonatal/young cats leave via partner Transfers (`36.2%`), whereas on PetFinder Malaysia Cats adopt faster than Dogs (`54.9%` vs. `46.3%` within 30d).
  2. **Mixed-breed baseline:** In Austin, 90%+ of municipal intakes carry a `"Mix"` label (`33.7%` vs. `32.8%` 30d adoption), whereas on PetFinder Malaysia pedigree/single-breed listings adopt much faster than local mixed-breed strays (`55.9%` vs. `46.3%` within 30d).
  3. **True intake-time sterilization:** Austin records `neutered_at_intake` before stay duration accrues, cleanly avoiding PetFinder's snapshot confounding (`Sterilized == Yes` appearing slower due to in-shelter sterilization).
