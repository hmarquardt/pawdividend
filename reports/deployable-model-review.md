# PawDividend deployable model review

**December 17, 2026 · Phase 2A independent review**

The shipped Austin logistic model reproduced at AUROC **0.5936**. Its predictions modestly beat a development-prevalence baseline overall and performed worse than that baseline for cats by Brier score. Treat the output as an exploratory Austin-derived signal. The model has no local validation that would support displaying individualized Malaysian probabilities or using them to authorize funds.

## Reproduced benchmarks

| Evaluation | Target and data | Reproduced result |
|---|---|---|
| Adoption EXP-003 | Malaysian historical listing `AdoptionSpeed`, 0–4. Frozen rescuer/exact-image group holdout, 3,005 rows. Research LightGBM ordinal with listing text, metadata and frozen image embeddings. | QWK 0.4150 (group bootstrap 95% interval 0.3658–0.4664), class-4 AUROC 0.7746, Brier 0.1622. Static LightGBM QWK 0.3200, class-4 AUROC 0.7281. |
| Pawpularity EXP-005–007 | Historical competition score, continuous regression. Cached frozen embeddings. | Best development-selected head RMSE 18.1927 (group bootstrap interval 17.4860–18.8901). 400 px result 18.1862. Transfer-safe cohort 18.0305. |
| Austin EXP-004 richer model | Adoption within 30 days of municipal intake. Filtered temporal test. | On 22,533 test rows, rich-feature logistic AUROC 0.6866 and rich-feature LightGBM 0.8130. On 21,785 rows from animals unseen during training, LightGBM AUROC 0.8149 (0.8093–0.8203), Brier 0.1673. |
| Austin shipped model | Absence of recorded adoption by day 30 after municipal intake. Eight binary terms, 138,409 development and 25,444 temporal test episodes. | AUROC 0.5936, Brier 0.2253, prevalence 0.6488. Same artifact and released metrics reproduced to the reported precision. |

Reproduction used `scripts/10_run_pawpularity_experiments.py`, `11_run_adoption_experiments.py`, `12_run_austin_validation.py` and `16_train_open_fallback_models.py` in a temporary tree. Cached embedding extraction was outside this review. All input hashes in the fallback artifact matched the local source snapshots. The original artifacts were preserved.

Competing events such as transfer and return to owner are counted as non-adoption even when they end the stay quickly. The Austin outcome is neither length of stay nor placement welfare. The binary research model estimates the opposite label for the same conceptual 30-day event with a different follow-up cohort. Complementing both predictions and labels leaves AUROC unchanged on a common cohort. The Malaysia model has a different starting event, ordinal horizon, features and population. On the same 21,785 unseen, sufficient-follow-up episodes used in EXP-004, the frozen fallback scored AUROC 0.5944 and Brier 0.2264, versus 0.8149 and 0.1673 for the richer LightGBM. This same-row check rules out the test cohort alone as the explanation. Neither the comparison nor the matched-row scores isolate the effect of feature choice, model architecture or the training-cohort differences.

## Findings and reproduction

### High · ML-01 · Validation cohort and calibration

Join the filtered episodes from `aifurgood.austin_validation._construct_episodes` to the frozen fallback model. Train is through 2022 and test starts in 2023. Define repeat animals from the intersection with training, and flag right-censored test episodes whose recorded follow-up is under 30 days. Preserve other competing events as known negatives for the adoption outcome. This finds **814 test episodes across 710 repeat animals** and **451 early-censored episodes**. The Phase 1 report's description of all test episodes as unseen is contradicted. The code gives those 451 censored episodes positive non-adoption labels before the horizon is known.

One independent evaluation applied the artifact intercept and coefficients to the documented eight inputs and compared to the fixed training prevalence 0.6742. Calibration slope and intercept are diagnostics from regressing observations on artifact logits. They are in-sample summaries of the held-out scores and were never applied to the artifact.

| Segment | N | Observed non-adoption | Mean prediction | AUROC | Brier | Constant Brier |
|---|---:|---:|---:|---:|---:|---:|
| All temporal test episodes | 25,444 | 64.88% | 67.91% | 0.5936 | 0.2253 | 0.2285 |
| Unseen animals and known follow-up | 24,183 | 63.99% | 67.80% | 0.5944 | 0.2281 | 0.2316 |
| EXP-004 matched unseen test cohort | 21,785 | 64.45% | 67.83% | 0.5944 | 0.2264 | 0.2300 |
| Dog | 12,128 | 64.31% | 61.18% | 0.6172 | 0.2216 | 0.2305 |
| Cat | 13,316 | 65.41% | 74.04% | 0.5943 | 0.2286 | 0.2267 |

Overall slope was 0.6025 and intercept 0.1489. An ideal slope is 1 and intercept is 0. Prefer a cohort with 30 days of ascertainment or competing-risks methods with censoring and validate decisions on a forward, animal-grouped and shelter-grouped test. Show calibration, average precision, clustered paired Brier differences and subgroup errors. The gate applies to public probability claims and any live reliance.

### High · ML-02 · Uncertainty drives decisions without validation

Call `IntelligenceService.estimate_adoption_difficulty` with a mixed-breed dog at 36 months and just over 36 months. The point score jumps from **0.7151** to **0.7801**. Missing age returned a rule score of **0.63** and the interval **[0.43, 0.83]**. The logistic bands combine an inverse information matrix with fixed logit-scale margins of 0.25 or 0.40. The fitted age indicators and intercept are nearly collinear for the common rows and the covariance adds an arbitrary ridge term. Repeated Austin episodes further challenge the independent-observation interpretation. The rule interval uses a fixed spread. The visual heuristics use fixed plus/minus values. None demonstrates 95% Malaysian coverage.

Follow the resulting score to `attention_disparity_index`, the ranked donor feed and the ledger's reversion priority. These components can change which needs get a share of the grants. Remove confidence-level labels, make the model's role explicit and default to documented need or operator review for grant funding until cross-site calibration and prospective utility are established. Use an abstention category for sparse or out-of-distribution inputs. This blocks quantitative public claims and live use of these scores for money movement.

### Medium · ML-03 · Inputs, preprocessing and explanation

| Input or claim | Observed mismatch | Remedy and gate |
|---|---|---|
| Species and age | Present at intake and in service. Austin age parsing maps reported age units into months and the web casts form input to a number with different form and API maxima. Small age changes at bucket cuts can materially change the score. | Test boundary parity, standardize units, and use a smooth monotone relationship where justified with open data. Public model claim and live quality. |
| Mix and stray | Austin infers mix from breed text and defines stray from shelter intake type. The browser sends both as true even though neither has a UI control. Unknown mix takes the same coefficient path as false, with a wider band. Austin's mix coefficient was approximately −0.011, while surfacing copy can imply a large attention disadvantage. | Add explicit intake values with an unknown category, document semantics, and generate explanations tied to the actual score and evidence. Public usability and model claims. |
| Research features | The Malaysian benchmark uses listing metadata, potentially mutable fee/care/media fields, text, and image representations. Austin EXP-004 additionally uses intake condition/type, sex, neuter status, name availability and episode number. The demo lacks a comparable historical care and episode system. | Establish prediction-time availability and define which factors are appropriate by policy. Preserve the no-penalty rule for care markers and protect against proxy use. Any deployable model must use separately cleared data. |
| Photo score | Without the ONNX file the service computes resolution, brightness, contrast and edge energy. The optional path distorts aspect ratio by resizing directly to 224×224 and adjusts scores by embedding dispersion. Torchvision V2 documents resize plus center-crop. This service has no supervised head or outcome validation for those image-based numbers. | Show a bounded image-quality assessment, with missing-photo behavior, and measure human interpretability and usefulness. If retaining the backbone, align preprocessing and verify encodings across frameworks. Public visual-score claims. [Torchvision V2 preprocessing](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.mobilenet_v3_large.html) |

Care and fee fields are absent from the released adoption coefficient vector. That structural control is verified. It does not establish that a welfare/attention composite is fair across different shelters, species, foster policies, care needs, age groups or missing-data patterns.

## Licensing and feasible improvement

The downloaded legacy City snapshots and the official listings identify both sources as Public Domain. That supports release of the Austin-derived coefficient artifact, with provenance and citation. The local 3.7 KB JSON is numerical rather than record-level. Intake name presence appears only in the richer research fit. The stable data source is the legacy export through May 5, 2025. Treat the new shelter system as a different dataset requiring separate terms and compatibility review. Torchvision expressly documents that weight or training-dataset terms may differ from library terms. Keep the optional private ONNX out of the proposed release until that specific artifact's rights and provenance are established. This is release due diligence, with project-level license documentation still open. [Austin intake license](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm), [Austin outcome license](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-/9t4d-g238), [Torchvision weight terms](https://docs.pytorch.org/vision/main/models.html)

1. Begin with a documented welfare-only comparator and the current eight inputs, using proper prediction-time availability. Evaluate prevalence, smoothed age/species models, interactions and small additive models on the same forward sufficient-follow-up cohort. Tune on development only.
2. Evaluate added pre-intake context only where it is collected consistently by partner shelters and cleared for reuse. With versioned, separately licensed open data from more than one shelter, use group and time splits and report feature ablations with paired, clustered intervals. Preserve the original holdouts as historical references.
3. Calibrate on a separate recent development period and freeze thresholds. Run a prospective silent evaluation on independently consented or openly licensed records. Compare the scores with human welfare prioritization and measure disagreement, ranking stability and any change to case outcomes across groups.
4. Publish a model card specifying the decision time, competing outcomes, missingness, validated setting and policy limits. A useful public sandbox can demonstrate the funding workflow with documented synthetic priorities while model work continues.
