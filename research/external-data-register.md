# External Research Data Register

**Phase:** 0A — Research Foundation and Data Discovery  
**Evidence classification:** Access terms, licenses, and repository metadata are **observed** from authoritative repository endpoints/documentation (2026-12-17); local file sizes and row counts for acquired datasets are **observed** after download; unacquired candidate sizes/variable counts are **observed** from published repository documentation.

## Summary Matrix

| ID | Dataset | Priority | Status | License / Terms | Acquisition Feasibility |
|---|---|---|---|---|---|
| EXT-01 | Karlan & List (2007) Charitable Giving (`doi:10.7910/DVN/27853`) | **P1 (Core Causal)** | **Acquired & Verified** | CC0 1.0 Public Domain | High — direct Dataverse API, no login |
| EXT-02 | Austin Animal Center Intakes & Outcomes (2013–2025) | **P2 (Survival Benchmark)** | **Acquired & Verified** | Public Domain (`PUBLIC_DOMAIN`) | High — direct Socrata CSV export |
| EXT-03 | Criteo Uplift Modeling (`criteo-uplift-v2.1`) | P3 (Methodological Optional) | **Evaluated — Deferred** | CC BY-NC-SA 4.0 | Medium — ~300 MB gz / ~3.5 GB raw |
| EXT-04 | KDD Cup 1998 Donor Response (`kddcup98`) | P3 (Optional Benchmark) | **Evaluated — Hold** | Legacy notification & PVA confidentiality rules | Low-Medium — legacy terms require custodian notification |
| EXT-05 | DonorsChoose Historical Data (`ICPSR 37898`) | P3 (Optional Crowdfunding) | **Evaluated — Hold** | Hybrid Public/Restricted ICPSR DUA | Low — formal ICPSR application & DUA |
| EXT-06 | Dallas Animal Services Shelter Data | P3 (Optional Shelter) | **Discovered — Cataloged** | City Open Data Portal Terms | High — direct Socrata/portal export |
| EXT-07 | Sonoma County Animal Services Intake & Outcome | P3 (Optional Shelter) | **Discovered — Cataloged** | County Open Data Portal Terms | High — OData/CSV export |
| EXT-08 | Long Beach Animal Shelter Intakes & Outcomes | P3 (Optional Shelter) | **Discovered — Cataloged** | City Open Data Portal Terms | High — Opendatasoft/CSV export |
| EXT-09 | Louisville Metro Animal Services (LMAS) | P3 (Optional Shelter) | **Discovered — Cataloged** | City Open Data / ArcGIS Hub | High — CSV/GeoJSON export |
| EXT-10 | Shelter Animals Count (SAC) National Aggregate | P3 (Reference Benchmarks) | **Discovered — Cataloged** | SAC Terms (aggregate public dashboards) | Medium — aggregate reporting only |
| EXT-11 | Karlan, List & Shafir (2011) Small Matches | P2 (Causal Follow-up) | **Discovered — Cataloged** | Journal/author replication terms (review before use) | Medium — verify replication package availability |

---

## Detailed Dataset Entries

### EXT-01: Karlan & List (2007) — Randomized Charitable-Giving Matching Experiment
- **Authoritative Source:** Harvard Dataverse (`doi:10.7910/DVN/27853`), replicating *Does Price Matter in Charitable Giving? Evidence from a Large-Scale Natural Field Experiment*, American Economic Review 97(5):1774–1793 (also mirrored on openICPSR `113224`).
- **Access Requirements:** Harvard Dataverse API returns dataset metadata and license freely, while direct Dataverse file download requires interactive `guestbookID 80` and openICPSR requires user login. The exact unmodified `5,367,918`-byte Stata file (`AER merged.dta`, matching Dataverse `originalFileSize` for file ID `2507132`) is also publicly hosted in Stanford GSB's educational mirror (`gsbDBI/ExperimentData`).
- **License & Redistribution Restrictions:** **CC0 1.0 Universal** (verified via Harvard Dataverse API JSON metadata for `doi:10.7910/DVN/27853`); standard academic citation expected (`Karlan & List, 2007`).
- **Dataset Size:** `AER merged.dta` = **5,367,918 bytes** (5.12 MB), **50,083 prior-donor observations × 51 variables** (`observed` locally).
- **Relevant Variables:** Randomized `treatment` / `control`, match `ratio` (`ratio2`, `ratio3` for `1:1`, `2:1`, `3:1`), match threshold `size` (`size25`, `size50`, `size100`, `sizeno`), suggested ask `ask` (`askd1`–`askd3`), outcomes `gave` (binary donation), `amount` (USD gift), `amountchange`, and pre-treatment donor history (`freq`, `years`, `hpa`, `mrm2`, `dormant`, `female`, `couple`, state/zip demographics).
- **Research Applicability:** Primary causal benchmark for **H4** (sponsor match allocation policy evaluation vs uniform/fixed match or direct grant using IPW/doubly robust off-policy evaluation).
- **Population & Geographic Limitations:** US prior donors to a single liberal/civil-rights nonprofit solicited via direct mail in 2005; not an online Malaysian animal welfare audience.
- **Potential Biases:** Direct-mail selection bias (prior donors only), political/issue framing specificity, absence of real-time digital UX friction, and sparse ~2.06% overall response rate (1.79% control, 2.20% pooled match) making complex CATE heterogeneity vulnerable to overfitting.
- **Acquisition Feasibility & Status:** **Acquired locally** (`data/external/karlan_list_2007/AER merged.dta`) with exact byte-size (`5,367,918`) verified against Harvard Dataverse metadata and MD5/SHA-256 checksums logged in `artifacts/public/external_data_manifest.json`.

---

### EXT-02: Austin Animal Center Historical Intakes & Outcomes (10/01/2013 – 05/05/2025)
- **Authoritative Source:** City of Austin Open Data Portal (`data.austintexas.gov`), Socrata datasets `wter-evkm` (Intakes) and `9t4d-g238` (Outcomes). Note: post-May 2025 live ShelterBuddy datasets carry unspecified license terms and were deliberately excluded; legacy `rows.csv?accessType=DOWNLOAD` returned HTTP 410 Gone (deprecated Dec 2026), so acquisition used the paginated SODA `/resource/{id}.csv` endpoint.
- **Access Requirements:** Direct Socrata SODA API CSV/JSON download; no account or fee required.
- **License & Redistribution Restrictions:** **Public Domain** (`licenseId: PUBLIC_DOMAIN` verified in Socrata view metadata); free for secondary analysis and redistribution.
- **Dataset Size (`observed` locally):**
  - `aac_intakes_2013_2025.csv`: **173,812 rows × 12 columns** (32.33 MB; **156,287 unique `animal_id`s**; 2013-10-01 to 2025-05-04 UTC).
  - `aac_outcomes_2013_2025.csv`: **173,775 rows × 12 columns** (25.22 MB; **156,237 unique `animal_id`s**; 2013-10-01 to 2025-05-05 UTC; **155,423 shared `animal_id`s**).
- **Relevant Variables:** `animal_id`, `datetime`, `animal_type` (Dog 94,608, Cat 69,324, Other 8,968, Bird 878, Livestock 34 in intakes), `breed`, `color`, `age_upon_intake` / `age_upon_outcome`, `sex_upon_intake` / `sex_upon_outcome`, `intake_type`, `intake_condition`, `outcome_type` (Adoption 84,598, Transfer 48,689, Return to Owner 25,691, Euthanasia 10,833, Died 1,672, etc.), `outcome_subtype`.
- **Research Applicability:** Independent continuous-time survival / length-of-stay and competing-risks benchmark to sanity-check PetFinder's interval-censored `AdoptionSpeed` patterns (**H1** / **H5**).
- **Population & Geographic Limitations:** Municipal open-admission shelter in Austin, Texas (US no-kill policy environment); differs substantially from Malaysian independent rescuers and shelter networks.
- **Potential Biases:** Repeat encounters (`13,487` animals with repeat intakes; `13,507` with repeat outcomes) require chronological pairing; intake age is estimated; `outcome_subtype` is null in `94,115` rows (`54.2%`) and `name` is null in ~28.7% of rows.
- **Acquisition Feasibility & Status:** **Acquired locally** in `data/external/austin_animal_center/` with exact SODA row counts and SHA-256 checksums verified.

---

### EXT-03: Criteo Uplift Modeling Dataset (`criteo-uplift-v2.1`)
- **Authoritative Source:** Criteo AI Lab (`ailab.criteo.com`) & Hugging Face (`criteo/criteo-uplift`).
- **Access Requirements:** Direct public download via HTTPS or Hugging Face `datasets`.
- **License & Redistribution Restrictions:** **CC BY-NC-SA 4.0** (NonCommercial, ShareAlike); incompatible with any commercial derivative redistribution unless strictly separated.
- **Dataset Size:** ~297–311 MB compressed (`criteo-research-uplift-v2.1.csv.gz`), ~3.2–3.55 GB uncompressed, ~13,979,592 rows × 16 columns.
- **Relevant Variables:** Anonymized continuous features `f0`–`f11`, `treatment` (85% treated / 15% control), `exposure`, `visit`, `conversion`.
- **Research Applicability:** Optional high-sample stress-test for uplift / causal forest / Qini curve evaluation algorithms (**H4** methodology only).
- **Population & Geographic Limitations:** Online commercial display advertising impressions; zero charitable-giving or animal-welfare semantics.
- **Potential Biases:** Heavy treatment imbalance (85/15), extreme class sparsity on `conversion`, and opaque anonymized/randomly projected features preventing domain interpretability.
- **Acquisition Feasibility & Status:** **Not acquired in Phase 0A** (3.55 GB uncompressed disk/RAM overhead on 16 GB M2 and non-charitable domain make Karlan & List 2007 strictly superior for Phase 0A).

---

### EXT-04: KDD Cup 1998 Donor Response Dataset (`kddcup98`)
- **Authoritative Source:** UCI Machine Learning Repository / KDD Archive (`https://kdd.ics.uci.edu/databases/kddcup98/kddcup98.html`).
- **Access Requirements:** Publicly downloadable archive, subject to legacy data custodian conditions.
- **License & Redistribution Restrictions:** **Restricted historical conditions** — users must notify dataset custodians (Epsilon / Ismail Parsa & Ken Howes) of results, send copies of publications, and must not name the sponsoring organization (Paralyzed Veterans of America) in educational/training materials.
- **Dataset Size:** 95,412 learning rows + 96,367 validation rows (191,779 total); ~235 MB uncompressed across 481 variables.
- **Relevant Variables:** `TARGET_B` (binary donation response), `TARGET_D` (USD donation amount), `CONTROLN`, 479 demographic, census, and RFM (Recency, Frequency, Monetary) direct-mail history variables.
- **Research Applicability:** Observational two-part donor propensity × gift size modeling benchmark (no randomized match treatment).
- **Population & Geographic Limitations:** US lapsed direct-mail donors in the 1990s; purely observational without experimental match arms.
- **Potential Biases:** Lapsed-donor selection, 1990s postal mail economics, and ~5% response rate with many missing demographic/promotion columns.
- **Acquisition Feasibility & Status:** **Held (not acquired)** due to legacy notification/confidentiality obligations and lack of randomized treatment assignment.

---

### EXT-05: DonorsChoose Historical Open Data (`ICPSR 37898`)
- **Authoritative Source:** ICPSR Study 37898 (*DonorsChoose Open Data, United States, 2002–2019*) and legacy Kaggle competition snapshots (up to 2018).
- **Access Requirements:** ICPSR registration plus formal Restricted-Use Data Use Agreement (DUA) for full essays/impact letters; public-use tables still require ICPSR account & terms acceptance.
- **License & Redistribution Restrictions:** Strict non-reidentification and statistical-use-only agreement; no redistribution of raw ICPSR files.
- **Dataset Size:** 2,149,817 classroom projects (28 public + 6 restricted variables), 11,377,479 donations (11 variables), 13,291,370 resource rows.
- **Relevant Variables:** Project cost, category, school poverty/free-lunch tier, donation amounts, timestamps, and corporate matching indicators.
- **Research Applicability:** Multi-project online charitable crowdfunding allocation and corporate-match dynamics (**H4**/**H5** analogies).
- **Population & Geographic Limitations:** US K–12 public school teacher supply requests; corporate match campaigns are not randomized across projects.
- **Potential Biases:** Observational confounding (corporate matches target specific states/categories), teacher selection effects, and platform rule changes over 2002–2019.
- **Acquisition Feasibility & Status:** **Held (not acquired)** due to ICPSR DUA overhead and large relational footprint unnecessary for Phase 0A.

---

### EXT-06 to EXT-11: Additional Discovered Animal Welfare & Fundraising Candidates
- **EXT-06 — Dallas Animal Services Shelter Data** (`dallasopendata.com`): Municipal Chameleon shelter records (intakes/outcomes, breeds, medical/behavioral notes); open city portal; good secondary US validation if needed for length-of-stay generalization.
- **EXT-07 — Sonoma County Animal Services Intake & Outcome** (`data.sonomacounty.ca.gov`): County shelter intake/outcome records via OData/CSV; smaller volume (~thousands/year); useful for small-shelter variance checks.
- **EXT-08 — Long Beach Animal Shelter Data** (`data.longbeach.gov`): Intakes, outcomes, intake conditions, and geocoordinates; open city portal; useful for competing-risks replication.
- **EXT-09 — Louisville Metro Animal Services (LMAS)** (`data.louisvilleky.gov`): Historical intake/outcome activity logs; open municipal portal.
- **EXT-10 — Shelter Animals Count (SAC)** (`shelteranimalscount.org`): US national aggregate shelter statistics (no individual animal microdata publicly downloadable); useful only for macro context.
- **EXT-11 — Karlan, List & Shafir (2011) (*Small Matches and Charitable Giving*, J. Public Economics)**: Follow-up field experiment showing weaker/heterogeneous match effects across contexts; important counterfactual reference to prevent over-extrapolating Karlan & List (2007).
