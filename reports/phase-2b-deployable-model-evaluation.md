# Phase 2B deployable model evaluation

The sandbox serves documented welfare rules and photo-quality diagnostics. It loads no fitted prediction artifact. Donor browsing and sponsor reversion use welfare scores. Age, breed, photo quality and assumed adoption probability do not drive financial allocation. The historical Austin coefficient artifact remains available for research provenance. It supplies no current sandbox metric.

The revised evaluation uses public-domain Austin intake and outcome snapshots with a frozen protocol, source hashes and aggregate cohort fingerprints. It treats events after re-intake and ambiguous exits conservatively. The endpoint label is absence of a recorded Austin adoption within 30 days of intake. Transfers, return to owner and other terminal events count as competing outcomes, and unascertained episodes are excluded from binary metric denominators. [Protocol](../research/phase-2b-austin-protocol.md) · [Cohort freeze](../artifacts/public/phase2b_austin_cohort_freeze_v2.json) · [Full results](../artifacts/public/phase2b_austin_revalidation_v2.json)

| Derived metric | Forward Austin AUROC / Brier | Unseen-animal Austin AUROC / Brier |
|---|---:|---:|
| Training prevalence | 0.5000 / 0.2430 | 0.5000 / 0.2449 |
| Fixed intake rule | 0.5077 / 0.2458 | 0.4946 / 0.2482 |
| Logistic regression with separate calibration | 0.6452 / 0.2305 | 0.6433 / 0.2322 |
| LightGBM with separate calibration | 0.7372 / 0.2042 | 0.7372 / 0.2050 |

The forward evaluation contains 21,805 episodes, of which 21,788 have known labels and 874 come from animals with a pre-2021 Austin intake. The unseen track has 20,931 episodes and 20,916 known labels, with zero pre-2021 identities. Evaluation used 2021–22, after fitting on 105,901 episodes and calibrating on 8,288 episodes. Those evaluation years were available to earlier development fits. The existing 2023–25 holdout remained unused. The artifact reports animal-clustered intervals, average precision, reliability by score bin and bounds allowing either label for excluded outcomes.

The prior fallback reported 0.5936 AUROC with 814 temporal-test episodes from training animals and 451 episodes with under 30 days of follow-up. The revised numbers use different cohorts and definitions. An Austin intake process, baseline rate, competing-exit mix and data quality can differ materially from Malaysian rescuer listings. No result validates local adoption probability, individual uncertainty, welfare benefit or donor response. Further model work needs a new external cohort, subgroup calibration, and prospective review of actual decisions.

The City of Austin legacy records were verified against the existing public-domain catalog metadata. The newer shelter export and Dallas candidate have no verified grant in this review for the proposed row-level use. No additional records were acquired. Exact rights to release any PetFinder-trained parameters, embeddings or derivative heads remain pending the original challenge terms and organizer confirmation. [Austin intakes](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm) · [Austin outcomes](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-/9t4d-g238) · [Dallas catalog](https://www.dallasopendata.com/Services/Dallas-Animal-Shelter-Data-Fiscal-Year-2023-2026/uyte-zi7f)

The final protocol revision filters out all archived-period rows and limits exit ambiguity checks to the 30-day horizon. It corrected a cohort-construction issue found after the first local run, with no changes to model selection, dates or hyperparameters. The earlier aggregate is retained alongside the final revision. [Archived Phase 2B first run](../artifacts/public/phase2b_austin_revalidation.json)
