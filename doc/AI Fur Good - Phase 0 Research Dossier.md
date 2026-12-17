# AI Fur Good — Phase 0 research dossier

**Date:** 2026-12-16 · **Status:** Desk research initiated; architecture decision pending.  
**Working objective:** Build a low-cost, open-source digital fundraising engine that increases net support for shelters and independent rescuers, with a testable ML contribution. PawDividend is a research label, not a committed product name.

## 1. Competition constraints and decision criteria

The competition sponsor's indexed public announcement describes a 100-point evaluation: modeling 30, impact and viability 30, functionality and UX 20, cost and margin 10, and write-up/video 10. Videos are used to shortlist 100 entries before technical review. All categories are scored on a 0–4 scale. Category prizes: $5,000 each for low-cost deployment, verified community activity, and a paid digital feature. Teams may win a main prize and a category award; do not presume multiple category awards. Target Main + Budget Deployment first.

Deadline: 2027-02-28 23:59 UTC (17:59 Central); entry/merger deadline 2027-02-21; expected results 2027-04-30, possibly later. Keep the demo operational throughout judging. Submit a public reproducible Kaggle notebook, live demo, public code repository if applicable, cover/screenshots, <=3 minute YouTube video and <=1,500-word writeup. Explain who pays, how money flows, validation, monthly operating costs per 1,000 active users, and expected funding. No physical logistics. Use synthetic profiles and sandbox payments.

From user-provided rules/data tab: no automated requests to live PetFinder.my or production endpoints, no copying live listings; competition data noncommercial and must not be redistributed to unregistered people. Winners must release code under OSI-approved license and docs under an appropriate open license. Keep restricted data local/Kaggle, use fictional or independently licensable demo assets, review whether trained model artifacts can be distributed before public deployment, and avoid uploading raw competition data to external inference providers. Public repo should contain scripts, code, manifests, and allowed fixtures, not restricted input records. External data/models must be accessible under the stated reasonableness standard. No real money handling during research.

Sources:
- Official competition: https://www.kaggle.com/competitions/petfinder-ai-fur-good
- Rules: https://www.kaggle.com/competitions/petfinder-ai-fur-good/rules (user supplied text)
- Sponsor competition announcement, indexed search excerpt: https://www.petfinder.my/AIFurGood
- Eligibility and timeline should be reconfirmed with Kaggle before final submission.

## 2. Competitor landscape and hypotheses

The notebook titles provided by the entrant suggest early interest in adoption difficulty, funding need, Pawpularity, donor propensity, and shelter-days forecasting. Titles alone are not code review or proof of market saturation.

Established public services:

| Service | Existing mechanism | Research consequence |
|---|---|---|
| WoofTrax | walking/challenges supported by advertisers and sponsors | Activity donations alone are not novel; sponsor value and valid activity matter |
| GreaterGood | sponsor/advertising-funded daily clicks | An established no-user-payment model; not evidence that all engagement is financially viable |
| Waggle | veterinary bill crowdfunding; provider payment | Evidence and designated payments are a useful trust pattern, not a new invention |
| CUDDLY | verified rescue campaigns/wishlists/recurring donations | Generic crowdfunding is crowded |

References:
- https://wooftrax.com/how-it-works/
- https://wooftrax.com/charitypoints/
- https://help.greatergood.com/hc/en-us/articles/36787171453715-What-is-a-Click-To-Give-website-How-does-the-site-work
- https://www.waggle.org/about-us/how-we-work
- https://cuddly.com/about

## 3. Candidate mechanisms to compare

**A. Budget-constrained match engine (current research lead)**  
Serverless/static embeddable component for shelters. A sponsor commits a cap and permitted causes; donor optionally selects eligible campaigns with a real or simulated matching offer. Policy estimates incremental donor dollars per dollar of scarce sponsor budget. Measure incremental donations, not gross payment count. Allocate within sponsor restrictions, shelter need/fairness and non-overspend constraints. Cold-start donors receive a transparent, simple randomized offer or default rather than speculative personalization. Avoid sensitive demographic or political attributes in targeting. The default recommendation may be no match if evidence is weak.

**B. Verified useful engagement (second research direction)**  
Sponsor pays capped amounts for genuinely useful user actions, such as permitted synthetic adoption profile accessibility checks or educational quizzes. Verification and abuse handling create measurable technical requirements. No purchasing fake reviews, incentivized ad clicks or unnecessary location collection. Sponsor value proposition must be tested; real adoption-benefit outcomes cannot be claimed from task completion alone.

**C. Digital utility with a disclosed rescue share (third research direction)**  
Offer a narrowly scoped pet document organizer or adoption-profile coaching tool. Use retained records or actual image/model evaluation only in an authorized setting. Simulated checkout shows gross payment, cost, and beneficiary share. Demand and willingness to pay need independent validation; a classifier accuracy score is not evidence of sales.

Qualitative initial comparison: A has better direct evidence for causal fundraising ML; B strongest community fit but difficult sponsor ROI and bot data; C strongest premium fit, but willingness-to-pay data absent. Avoid a three-feature mega-app. Use a research gate to choose one central mechanism; alternatives can remain experimental.

## 4. A genuine fundraising experiment: matching-grant evidence

Karlan & List (2007), American Economic Review, 97(5):1774–1793, ran a randomized direct-mail fundraising experiment to more than 50,000 prior donors. Match availability increased response and donations, but larger ratios did not significantly add benefit. A later field study found weaker overall evidence and heterogeneous responses, so no universal match lift should be assumed.

- Paper: https://www.aeaweb.org/articles?id=10.1257/aer.97.5.1774
- Working paper, Table 2 and methods: https://www.nber.org/system/files/working_papers/w12338/w12338.pdf
- Actual replication archive listing AERtables1-5.dta (6.6 MB), code, README and LICENSE: https://www.openicpsr.org/openicpsr/project/113224/version/V1/view (doi:10.3886/E113224V1).
- Follow-up: Karlan, List & Shafir, *Small matches and charitable giving* (2011), https://doi.org/10.1016/j.jpubeco.2010.11.024.

First desk calculation from reported Table 2 working-paper means; USD per 1,000 prior-donor mail solicitations, assuming all individual contributions are fully matched at the stated ratio:

| Offer | Donor dollars | Sponsor match cost | Total including match | Incremental donor dollars vs control | Incremental donor dollars per sponsor dollar |
|---|---:|---:|---:|---:|---:|
| No match | 813 | 0 | 813 | 0 | n/a |
| 1:1 | 937 | 937 | 1874 | 124 | 0.132 |
| 2:1 | 1026 | 2052 | 3078 | 213 | 0.104 |
| 3:1 | 938 | 2814 | 3752 | 125 | 0.044 |

These are arithmetic transformations of published, rounded historical means, NOT independently reproduced individual-record results or statistically significant rankings. The all-match vs control response rate was approximately 2.2% vs 1.8%. Match cap details and group sampling matter. The experiment is an older US direct-mail context, not an online Malaysian animal rescue campaign. Compare against a direct grant of the same sponsor money, not solely no sponsor. Under that comparator the incremental gain comes from extra donor dollars, less operating/verification costs. Also measure any direct gift displacement; distinguish genuinely new sponsor funding from an already committed grant. If the sponsor would otherwise not give, separately report those assumptions. No extrapolation to PetFinder actual conversion.

A useful model question: **Can a budget-constrained targeting policy outperform a simple uniform match policy on held-out randomized donor outcomes, and when should the system abstain?** Not just "can we predict who gives?"

### Experimental protocol
1. Acquire primary replication package from source after reviewing LICENSE and access terms. Do not treat license as confirmed before reading it.
2. Freeze a deterministic split by donor before fitting; inspect metadata, duplicates, randomization balance, missingness, and intervention definitions. Preserve an untouched evaluation set.
3. Replicate aggregate response and amount estimates with uncertainty intervals.
4. Fit two-part baseline: probability of giving and expected gift conditional on giving, or directly regress expected gift. Compare global effect and a limited set of pre-treatment donor-history segments; compare regularized interaction logistic/two-part models with tree-based uplift only if sample size supports it. No post-treatment outcome leakage or sensitive-data targeting.
5. Measure calibration, held-out inverse-propensity-weighted/doubly robust policy value and uncertainty, incremental donor revenue per sponsor dollar, budget overspend (must be zero in transaction system), uncertainty around subgroup effects. Since response is sparse, complex heterogeneity may be indistinguishable from noise.
6. Compare no-match/direct-grant, uniform 1:1, random eligible offers, and largest donor-propensity heuristic. Model only retained if robust evidence beats simple policy at common budgets, not just in-sample accuracy. Report failed experiments too.
7. Separate policy evidence, transport limitations, and a hypothetical online simulation. A production pilot would need randomized opt-in donation interactions with measurement of donor response, sponsor cost, and user experience.

## 5. Dataset register

| Source | Evidence type | Proposed role | Limitations/review |
|---|---|---|---|
| PetFinder adoption challenge, 14,993 profiles | observed adoption speed bins | adoption delay risk as optional contextual feature, using ordinal calibration and group splits by rescuer when possible | not exact time-to-adoption or donor labels; competition use/noncommercial; data not obtained in this workspace |
| Pawpularity, 9,912 images | normalized engagement proxy | optional model of attention, and compare whether allocation counters popularity bias | page-view proxy is not donor intent or adoption; check linkage/duplicates before cross-dataset analysis |
| Austin historical intakes/outcomes, 2013-2025 | actual animal intake/exit events | independent survival/length-of-stay benchmark; public domain source | match repeat encounters chronologically; competing outcomes; geographic transport limitations |
| Karlan/List openICPSR 113224 | randomized match treatments and real donations | core policy benchmark | old US direct mail; review LICENSE |
| Criteo uplift | randomized ads with visit/conversion outcome | optional benchmark for method/generalization | no donation labels, anonymization/subsampling, license review; choose manageable sample |
| KDD Cup 1998 | real direct-mail response data | optional donor response benchmark | older domain; usage/notification conditions; hold until compliance verified |
| DonorsChoose | charitable project/donation data | investigate as optional secondary dataset | primary access described as research request; conditions not verified |
| Synthetic sponsor/activity/checkout logs | generated and labeled simulation | deterministic budget, security, concurrency and UX tests | no empirical conversion or fraud detection claims |

Sources:
- https://www.kaggle.com/competitions/petfinder-adoption-prediction/data
- https://www.kaggle.com/competitions/petfinder-pawpularity-score/data
- https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm
- https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-/9t4d-g238
- https://huggingface.co/datasets/criteo/criteo-uplift
- https://kdd.ics.uci.edu/databases/kddcup98/kddcup98.html
- https://www.donorschoose.org/data

Austin's historical outcomes portal lists approximately 174,000 outcome events and explicitly labels the historical data public domain. New-system data since May 2025 has unspecified license, so favor historical archive. The two starter datasets may support an attention/fairness hypothesis but don't force them into every design.

## 6. Unit economics, fraud and ownership

Use one unit: 1,000 monthly active users. Define activity, impressions, eligible offers, conversions, gross donor funds, sponsor funds actually earned/settled, payment fees, infrastructure/inference, manual review cost and channel/sponsor acquisition separately. Model in MYR as well as USD with parameterized exchange assumption, not a fabricated market conversion.

M+R 2026 nonprofit benchmarks: monthly giving represented 27% of 2025 online revenue; main donation-page conversion was 11% desktop and 8% mobile; $54 revenue per 1,000 delivered fundraising messages. These are different denominators and mostly US benchmark figures, not projected PetFinder outcomes. Source: https://mrbenchmarks.com/fundraising/ and https://mrbenchmarks.com/wp-content/uploads/2026/04/Benchmarks-Infographic-Mini-Zine.pdf.

Required sensitivity analysis: sponsor acquisition/concentration failure; low/medium/high conversion; displacing baseline donations; fraud/duplicate activity; sponsor caps and exhaustion; bot attack; malformed evidence; user consent; no network; payment timeout/retries; mid-checkout cap contention; review expense; low traffic/high traffic. Measure costs from load test and actual model runtime. No required LLM runtime. Budget server-side authoritatively with integer minor units, idempotent reference, transactional cap check, simulated payment ledger, transparent audit trail and no duplicated payout or funds committed past cap. Client-side inference can suggest policy but cannot grant money. Avoid misrepresenting sandbox funds as real donations.

## 7. First sprint plan and decision gate

- [x] Recover sponsor rubric, video screening and award criteria.
- [x] Identify existing digital fundraising mechanisms.
- [x] Identify real randomized charitable-giving replication dataset.
- [x] Compute first aggregate sponsor-efficiency comparison.
- [x] Identify independent public-domain shelter outcome data.
- [ ] User dataset finishes downloading; establish path to local archive or run inventory locally. No restricted records were supplied to this workspace.
- [ ] Verify replication package license, access, file hashes and schema; acquire without privileged third-party sharing.
- [ ] Inventory PetFinder archive structure, checksum, missingness, date coverage, rescuer grouping, images, label semantics and leakage.
- [ ] Replicate experiment, test simple match model and hold-out policy evaluation; report uncertainty.
- [ ] Run synthetic cap/fraud/no-sponsor scenarios with reproducible seeds and baseline comparisons.
- [ ] Research Malaysia-specific fundraising benchmarks and local shelter needs using legitimate accessible independent sources; plan non-binding outreach only if approved.
- [ ] Compare product candidates on data fit, demonstrable incremental impact, sponsor/user value, build scope, cost and category award alignment.
- [ ] Select architecture only after the evidence gate. Research lead A is provisional, not a commitment.

Suggested structure for eventual repo: research/ (source register, analyses, notebooks), src/ (inference, optimizer, server ledger and web UI), tests/ (simulation and abuse cases), docs/ (data license/privacy, model card, evaluation, cost report, submission). Exclude restricted inputs and secrets by default; no public release of restricted records.

## 8. Evidence status

This is the first research checkpoint, not trained ML results. External sources were located via public web search; PetFinder live listings were not accessed for data. Public competition announcement was read through indexed results. No competition archives or replication data have been downloaded into this workspace, no model has been trained, no repository or external deployment has been created, no sponsor has been approached, and no real payment was requested. Published matching experiment figures are an informative starting point, not a forecast or proof that an online shelter product works. Final rubric should be reconciled with Kaggle's Overview if the user obtains it.
