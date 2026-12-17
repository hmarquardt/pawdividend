# Scientific and economic claims register

| Claim area | Evidence classification | Supported wording and limits |
|---|---|---|
| Historical adoption and Pawpularity | Observed records and derived predictions | Historical benchmarks concern ordinal listing outcomes and image popularity. Adoption estimates using full-cohort preprocessing remain historical. The fold-local transform now fits training rows only. Updated competition performance requires a fresh frozen cohort and independent rerun. Keep animal-care decisions independent of the image scores. |
| Austin predictive candidates | Derived | On the specified known-label Austin cohorts the calibrated lightweight tree and logistic candidates improve Brier error over the training prevalence baseline. The app uses documented welfare rules. Local external performance and individual prediction intervals remain unknown. |
| Donor-targeting ML | Observed historical trial and estimated policies | At about 2.07% response in 10,017 historical holdout rows, the analysis was underpowered for heterogeneous effects. The capped learned policy versus fixed 1:1 estimated USD 37.09 per 1,000 solicitations, SE USD 188.71, approximate unadjusted Wald interval −332.78 to 406.96, Holm-adjusted p=1.0. The design did not establish reliable superiority or equivalence. Donor-level targeting remains excluded. |
| Match and direct-grant comparison | Estimated counterfactual | The archived matched-budget point estimates per 1,000 solicitations were USD 1,657.24 for direct grant, USD 1,694.38 for fixed 1:1 and USD 1,731.47 for capped learned matching with full reversion. Under those assumptions, incremental giving drives differences before costs. Retained balances, limited eligible supply, displacement and delays can change the result. |
| Reversion | Synthetic | The sandbox and revised simulator share the same integer allocation routine for the documented-welfare policy. Equal-budget output and lower-budget sensitivity scenarios are labeled separately. Model assumptions affect ranking comparisons, including correlation between synthetic adoption risk and photo scores. Reach, partial funding, full funding and organization concentration are outcomes of the simulation. Actual services delivered were not measured. |
| Donor behavior | Hypothetical | The demand stress lowers only the hybrid policy budget to 80% or 60% of the original amount. This is a sensitivity input. Platform conversion and elasticity remain unmeasured. |
| Actual incremental fundraising | Unobserved | No real gift, sponsor income, operating subsidy or care impact was measured. Simulated receipts are accounting evidence. |
| Operating costs | Estimated | See the following 1,000-MAU scenarios. Inputs include hypothetical gifts and sponsor uptake. Processor fees are modeled with illustrative rates and volume. |

Expected workload assumes 25 simulated gifts per month, USD 24 each, USD 360 of assumed sponsor match and a separate USD 18 allowance. Standalone estimates use USD 5 compute and USD 3 storage/backup/image budget assumptions plus full operating labor and simulated processing fees. Integrated estimates assume reuse of an existing charity platform, USD 3 incremental hosting and storage, half the verification, support and maintenance costs, and the same sponsor acquisition and processing costs. Neither set uses an actual quote, processor agreement or confirmed payer.

| 1,000 MAU, USD/month | Conservative | Expected | Favorable |
|---|---:|---:|---:|
| Standalone costs | 255.33 | 137.03 | 94.95 |
| Standalone gap after illustrative allowance | 247.23 | 119.03 | 57.15 |
| Charity-integrated costs | 142.61 | 84.97 | 68.46 |
| Integrated gap after illustrative allowance | 134.51 | 66.97 | 30.66 |

The charity operator would be accountable for settlement, eligibility, restricted-fund decisions, support and official donor documentation. The software provider would maintain software, security and observability under an agreement. Sponsor contributions and the charity's restricted gifts do not finance software operating charges without a separate arrangement. In all modeled scenarios the illustrated allowance leaves a subsidy gap. Verify costs and commitments with a partner before modeling realized economics.

[Local measurements and synthetic policy runs](../artifacts/public/phase2b_resources_and_economics.json) · [Historical causal artifact](../artifacts/public/causal_fundraising.json) · [Karlan and List study](https://www.aeaweb.org/articles?id=10.1257%2Faer.97.5.1774)
