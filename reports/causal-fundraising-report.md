# Causal Fundraising Policy Evaluation Report (EXP-008 & EXP-009)

**Evidence classification:** Observed historical US direct-mail randomized field experiment (`Karlan & List, 2007`, `AER merged.dta`, `n=50,083`), evaluated via honest cross-fitted AIPW / IPW estimators (`EXP-008`), plus modeled economic counterfactuals (`EXP-009`, **estimated**).  
**Geographic & domain scope:** 2005 US direct-mail solicitations to prior donors of a liberal/civil-rights organization; **NOT** validated Malaysian animal welfare online donor behavior.

---

## 1. Randomization Audit, Pre-Treatment Guard & Statistical Power

- **Frozen partition ([karlan_splits.parquet](file:///Users/hmarquardt/aifurgood/artifacts/private/splits/karlan_splits.parquet)):** `dev = 40,066` (5 stratified folds), untouched final holdout `= 10,017` (`seed = 42`).
- **Assignment propensities (`observed`):** Control `0.33319` (`1/3`), `1:1` `0.22229` (`2/9`), `2:1` `0.22231` (`2/9`), `3:1` `0.22221` (`2/9`). Strict positivity holds everywhere.
- **Strict feature guard:** Only pre-treatment donor-history RFM variables (`freq`, `years`, `year5`, `hpa`, `ltmedmra`, `mrm2`, `dormant`, missingness flags, and log transforms) were used for outcome modeling and policy targeting. All post-treatment variables (`amount`, `gave`, `amountchange`, `stateresponse*`) and sensitive demographic/political census attributes (`red0`, `blue0`, `pwhite`, `pblack`, `female`, `couple`, etc.) were strictly excluded.
- **Statistical power / MDE (`alpha=0.05`, `80%` power) on `n=10,017` holdout:** Minimum detectable effect between Control (`n ~ 3,339`) and any single arm (`n ~ 2,226`) is **`1.015` percentage points** in response rate (large relative to the `~0.42 pp` pooled match effect!) and **`$0.627` USD** in unconditional mean donation.

---

## 2. Policy Evaluation Results (5-Fold Dev OOF vs. Untouched 20% Holdout)

All learned policies (cross-fitted two-part Logistic+Ridge hurdle outcome model + cross-fitted Ridge AIPW CATE learner, plus dev-selected interpretable rule `dormant == 1`) were trained strictly on the `40,066` dev rows and evaluated **once** on the untouched `10,017` holdout via `1,000`-rep bootstrap CIs and Holm-Bonferroni multiple-comparison adjustment vs. `fixed_1to1`:

| Policy | Holdout Inc. Donor $/1k [95% CI] | Holdout Sponsor $/1k | Inc. Donor $ / Sponsor $ | Downside Prob ($<0$) | Holm-Bonferroni $p$ vs. 1:1 |
|---|---:|---:|---:|---:|---:|
| `no_match` | $0.00 [0.00, 0.00] | $0.00 | n/a | 0.000 | 1.000 |
| `fixed_1to1` | +$37.15 [-406.21, +512.64] | $847.19 | 0.0438 | 0.458 | ref |
| `fixed_2to1` | -$33.45 [-459.26, +363.38] | $1,553.20 | -0.0215 | 0.568 | 1.000 |
| `fixed_3to1` | +$222.63 [-213.56, +647.53] | $3,098.04 | 0.0719 | 0.163 | 1.000 |
| `random_1to1_matched_rate` | -$45.37 [-359.95, +334.99] | $367.40 | -0.1235 | 0.617 | 1.000 |
| `random_uniform_4arm` | +$218.43 [-201.41, +638.90] | $1,658.17 | 0.1317 | 0.175 | 1.000 |
| `interpretable_rfm_dormant_eq_1` | +$40.17 [-271.26, +397.12] | $325.78 | 0.1233 | 0.427 | 1.000 |
| `learned_uplift_uncapped_abstention` | +$61.67 [-372.18, +544.34] | $1,398.94 | 0.0441 | 0.403 | 1.000 |
| `learned_uplift_cap_75pct_b0` | +$103.78 [-158.51, +409.61] | $392.48 | 0.2644 | 0.245 | 1.000 |
| `learned_uplift_cap_50pct_b0` | +$74.24 [-146.65, +368.22] | $271.54 | 0.2734 | 0.305 | 1.000 |

### Key Empirical & Statistical Findings
1. **Honest null result on personalized match targeting (`H4`):** On the untouched `10,017` holdout, **every single Holm-Bonferroni adjusted $p$-value vs. `fixed_1to1` is `1.000`**, and every policy's 95% CI spans zero. Even on the larger `40,066` dev OOF set, `learned_uplift_cap_50pct_b0` yielded `-$4.04/1k` (`95% CI: [-$134.71, +$132.48]`) vs. `fixed_1to1`'s `+$140.18/1k` (`[-$99.69, +$380.37]`). At a ~2% response rate with heavy right-tailed donation amounts, complex ML personalization using only prior RFM history cannot reliably beat uniform `1:1` or simple abstention.
2. **Budget-efficiency advantage of selective abstention remains directional only:** While `learned_uplift_cap_50pct_b0` and `interpretable_rfm_dormant_eq_1` consumed ~62%–68% less sponsor budget (`$271.54`–`$325.78` vs. `$847.19`), their confidence intervals on leverage (`[-1.278, +0.709]` and `[-2.250, +0.690]`) remain too noisy for statistical confirmation.
3. **2:1 and 3:1 ratios remain dominated on cost:** On full dev (`n=40,066`), `fixed_2to1` (`eff = 0.1246`, CI `[0.0135, 0.2124]`) and `fixed_3to1` (`eff = 0.0342`, CI `[-0.0556, 0.1008]`) consume 2.3x–2.9x more sponsor funds than `fixed_1to1` (`eff = 0.1471`).

---

## 3. Direct-Grant Economic Counterfactual (`EXP-009`, **Estimated**)

Assuming a sponsor commits an initial budget $B_0 = \$847.19$ per 1,000 solicitations (`fixed_1to1` holdout spend):
- **Pure Direct Grant (No Match):** `$810.05` baseline donor + `$847.19` sponsor grant = **`$1,657.24`** reaching charity (`0` match friction).
- **Fixed `1:1` Match:** `$847.19` donor + `$847.19` match = **`$1,694.38`** (`+$37.14/1k` net gain before verification/payment fees).
- **50%-Capped Match (Unused `$575.65` Reverted to Charity as Direct Grant):** `$884.28` donor + `$271.54` match + `$575.65` reverted grant = **`$1,731.47`** (`+$74.23/1k` vs. direct grant).
- **50%-Capped Match (Unused Retained by Sponsor):** **`$1,155.82`** total to charity (`-$501.42/1k` worse for the charity than a direct grant!).

**Implication for product mechanism:** Matching only improves total charity support over an outright sponsor grant if (a) unused sponsor pools revert to the beneficiary or fund subsequent campaigns rather than vanishing, AND (b) incremental donor funds exceed platform + payment processing overhead. Simple `1:1` (or capped `1:1` with reversion) is empirically safer than complex individualized uplift targeting.
