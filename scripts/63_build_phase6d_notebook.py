#!/usr/bin/env python3
"""Phase 6D — generate the final reproducible competition notebook (clean, no outputs).

Builds notebooks/pawdividend_competition_notebook.ipynb plus a Kaggle kernel staging folder
(build/kaggle/pawdividend-competition-notebook/) containing kernel-metadata.json.
The notebook trains the Care Runway release model from the versioned Kaggle dataset.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "artifacts" / "public" / "phase6d_dataset_manifest.json"
OUT = ROOT / "notebooks" / "pawdividend_competition_notebook.ipynb"
KERNEL_STAGE = ROOT / "build" / "kaggle" / "pawdividend-competition-notebook"
KERNEL_SLUG = "pawdividend-competition-notebook"

CELLS: list[dict] = []


def md(text: str) -> None:
    CELLS.append({"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)})


def code(text: str) -> None:
    source = text.strip("\n")
    compile(source, "<notebook-cell>", "exec")
    CELLS.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
                  "source": source.splitlines(keepends=True)})


def git_commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kaggle-username", default="hmarquardt")
    parser.add_argument("--kernel-slug", default=KERNEL_SLUG)
    parser.add_argument("--kernel-title", default="PawDividend competition notebook")
    parser.add_argument("--kernel-stage", default=str(KERNEL_STAGE))
    parser.add_argument("--public", action="store_true", help="set kernel metadata is_private false (release)")
    parser.add_argument("--commit", default=None)
    parser.add_argument("--generated", default=None)
    args = parser.parse_args()
    kernel_stage = Path(args.kernel_stage)
    manifest = json.loads(MANIFEST.read_text())
    commit = args.commit or git_commit()
    generated = args.generated or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    expected = {entry: details["sha256"] for entry, details in sorted(manifest["files"].items())}
    expected_json = json.dumps(expected, indent=2)

    md(f'''# PawDividend — care, not popularity
### Competition notebook: research record and the shipped Care Runway Planner

**Project:** PawDividend (PetFinder.my *AI Fur Good*) — an open-source, simulation-only sponsor-matched pet-care fundraising workspace.
**Notebook build:** Git commit `{commit}` · **Data snapshot:** `{manifest["snapshot_version"]}` · **Generated:** {generated}

This notebook is the competition research record. It documents the full arc — the fundraising problem, what the PetFinder.my and donor-matching research found, why unsupported personalised targeting was rejected, how external shelter data was harmonised, and how the shipped **Care Runway Planner** was trained, validated, exported and wired into an operator decision. It also states clearly what the models do **not** decide.

**What is reproduced by execution here — and what is previously computed aggregate evidence**

| Layer | Status in this notebook |
|---|---|
| PetFinder.my dataset exploration | Aggregate view: live counts only if the restricted competition data is attached through Kaggle's authorised competition source; otherwise a previously computed aggregate table. Restricted records are never redistributed. |
| Donor-matching experiment (Karlan & List 2007) | **Executed here** from the CC0 microdata with a compact deterministic-split re-demonstration; the full Phase 0B frozen-split result is loaded from a public aggregate artifact and labelled *previously computed*. |
| External shelter data and harmonisation | **Verified here**: raw redistributable files are checksum-verified; the harmonised three-shelter snapshot is verified and summarised. Sonoma and Dallas raw records are not redistributed. |
| Care Runway release model | **Trained here** from the harmonised snapshot (Austin, Long Beach, Louisville fit periods). |
| Chronological validation and statistical baselines | **Computed here**: model vs pooled and domain-local Aalen–Johansen baselines. |
| External Sonoma / Dallas evaluation | **Previously computed aggregate evidence** (raw external records are not redistributed; lawful reproduction instructions are in the closing notes). |
| Compact export and numerical parity | **Computed here**; compared against the deployed Phase 6C artifact. |
| Fundraising targets, uncertainty, abstention and manual budgeting | **Computed here** with the pure-Python scorer built from the model trained above. |

**Runtime and environment:** CPU only, internet not required, expected **a few minutes**; no GPU, no paid API, no production API dependency, no private credentials. Seeds are fixed (`SEED = 42`); the model and validation protocols match the deployed Phase 6C implementation.

**Claims discipline:** nothing here is Malaysian predictive validation, and no measured increase in donations, adoptions or animal welfare is claimed. The planner suggests an operator-editable thinking estimate; it never sets eligibility, priority, ranking, matching or funding.'''.replace("{manifest[", "{manifest["))

    md('''## How to run this notebook on Kaggle

1. Create/open a Kaggle notebook and attach the dataset **`hmarquardt/pawdividend-care-runway-data`** (version `v1.0.0`). If you prefer the CLI, see `doc/kaggle-sync-and-reproducibility-guide.md`; the ready-to-push kernel folder is built by `scripts/63_build_phase6d_notebook.py`.
2. Optional: attach the PetFinder.my competition data through Kaggle's authorised competition source (`petfinder-adoption-prediction`) to compute the PetFinder aggregates live. The notebook runs without it using the clearly labelled previously computed aggregate table.
3. Settings: **CPU**, internet **off**, accelerator **none**. All libraries used here (NumPy, pandas, LightGBM, scikit-learn, Matplotlib) are pre-installed in the Kaggle Python image; versions are printed in the first code cell.
4. **Run all.** Every data file is SHA-256 verified against the snapshot manifest; the notebook fails closed on any checksum mismatch.
5. Expected outputs: 8 figures and ~4 metric tables; wall-clock time on Kaggle CPU should be well under five hours (locally a few minutes). Runtime, environment and reproduced metrics are printed so they can be recorded in the execution log.

For the authoritative discussion see `reports/phase-5a-final-writeup.md` (write-up), `doc/care-runway-model-card.md` (model card), `reports/phase-6b-release-candidate-report.md` (full Phase 6B validation) and `reports/phase-6c-findings.md` (shipped verification).''')

    code(r'''
import hashlib
import json
import math
import os
import platform
import sys
import time
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import lightgbm
import sklearn
from IPython.display import display
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

SEED = 42
np.random.seed(SEED)
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10.5, "axes.labelsize": 9.5, "xtick.labelsize": 8.5,
                     "ytick.labelsize": 8.5, "legend.fontsize": 8.5})
print("python     ", sys.version.split()[0])
print("platform   ", platform.platform())
print("numpy      ", np.__version__)
print("pandas     ", pd.__version__)
print("scikit-learn", sklearn.__version__)
print("lightgbm   ", lightgbm.__version__)
print("matplotlib ", matplotlib.__version__)
print("seed       ", SEED)
''')

    code(r'''
EXPECTED_SHA256 = __EXPECTED_SHA256__


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _find_snapshot_file(relative: str) -> Path:
    roots = []
    if os.environ.get("PAWDIVIDEND_KAGGLE_DATA"):
        roots.append(Path(os.environ["PAWDIVIDEND_KAGGLE_DATA"]))
    roots += [Path("build/kaggle/pawdividend-care-runway-data"), Path("../build/kaggle/pawdividend-care-runway-data"),
              Path("build/kaggle/pawdividend-care-runway-data-release"), Path("../build/kaggle/pawdividend-care-runway-data-release")]
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        roots += [kaggle_input] + sorted(p for p in kaggle_input.iterdir() if p.is_dir())
    for root in roots:
        if not root.exists():
            continue
        direct = root / relative
        if direct.is_file():
            return direct
        nested = sorted(root.glob("*/" + relative))
        if nested:
            return nested[0]
    if kaggle_input.is_dir():
        matches = sorted(kaggle_input.rglob(Path(relative).name))
        if matches:
            return matches[0]
    raise FileNotFoundError(f"Snapshot file not found: {relative}")


INPUTS = {}
manifest_rows = []
for rel, expected in sorted(EXPECTED_SHA256.items()):
    path = _find_snapshot_file(rel)
    actual = _sha256(path)
    if actual != expected:
        raise SystemExit(f"Checksum mismatch for {rel}: expected {expected}, found {actual}")
    INPUTS[rel] = path
    manifest_rows.append({"file": rel, "MB": round(path.stat().st_size / 1e6, 2),
                          "sha256": actual[:16] + "...", "verified": True})

AUSTIN_INTAKES = INPUTS["pawdividend_austin_intakes_2013_2025.csv"]
AUSTIN_OUTCOMES = INPUTS["pawdividend_austin_outcomes_2013_2025.csv"]
LONG_BEACH = INPUTS["pawdividend_long_beach_intakes_outcomes.csv"]
LOUISVILLE = INPUTS["pawdividend_louisville_intake_outcome.csv"]
KARLAN = INPUTS["pawdividend_karlan_list_AER_merged.dta"]
EPISODES = INPUTS["pawdividend_shelter_episodes_three_shelters.parquet"]
AGG_RELEASE = INPUTS["pawdividend_agg_phase6b_release_candidate.json"]
AGG_ABLATION = INPUTS["pawdividend_agg_phase6b_ablation_and_temporal.json"]
AGG_EXAMPLES = INPUTS["pawdividend_agg_phase6b_planner_examples.json"]
AGG_AJ = INPUTS["pawdividend_agg_phase6a1_multi_shelter_validation.json"]
AGG_INVENTORY = INPUTS["pawdividend_agg_phase6a1_dataset_inventory.json"]
AGG_AUDIT = INPUTS["pawdividend_agg_phase6a1_harmonization_audit.json"]
AGG_ADOPTION = INPUTS["pawdividend_agg_adoption_experiments.json"]
AGG_PAW = INPUTS["pawdividend_agg_pawpularity_experiments.json"]
AGG_CAUSAL = INPUTS["pawdividend_agg_causal_fundraising.json"]
DEPLOYED_MODEL = INPUTS["pawdividend_model_care_runway_release_v1.json"]

PF_TRAIN = None
for candidate in (os.environ.get("PAWDIVIDEND_PETFINDER_TRAIN"),
                  "/kaggle/input/petfinder-adoption-prediction/train/train.csv"):
    if candidate and Path(candidate).is_file():
        PF_TRAIN = Path(candidate)
        break

display(pd.DataFrame(manifest_rows))
print("snapshot verified:", len(INPUTS), "files |", round(sum(p.stat().st_size for p in INPUTS.values()) / 1e6, 1), "MB")
print("PetFinder competition train.csv attached:", PF_TRAIN is not None)
''')

    md('''## 1. The fundraising problem and research hypotheses

In Malaysia an animal's chance can depend on whether its photo travels. A photogenic puppy is shared; an older dog, a plain-looking cat or a medical case waits at the back of the feed. Rescuers work alone and cannot easily answer a basic question: **how long might this animal need care, and what should I ask for?** PawDividend is an open-source, simulation-only fundraising workspace: needs are ordered by documented care (never photo appeal), a sponsor can match a gift 1:1 up to a cap, and every simulated posting reconciles in integer minor units across MYR and USD. The shipped machine-learning component is the **Care Runway Planner** — a planning estimate of days in care and a suggested, operator-editable fundraising target.

The research record behind the product is summarised below; each line is either reproduced later in this notebook or loaded from a public aggregate artifact and labelled *previously computed*.

| ID | Research question | Outcome | Evidence class |
|---|---|---|---|
| H1 | Can pre-outcome listing traits and image representations rank PetFinder.my adoption difficulty above baselines? | Best grouped-holdout ordinal QWK ≈ 0.415 and Class-4 AUROC ≈ 0.775 (n = 3,005); simple baselines lower; restricted competition records | Previously computed aggregate evidence (not redistributed) |
| H2 | Does photo appeal (Pawpularity) carry a usable signal? | Frozen ConvNeXt-Tiny ridge holdout RMSE ≈ 18.19 vs 20.73 constant-mean baseline; twelve hand-crafted photo-quality flags ≈ 20.76 (failed the pre-registered gate) | Previously computed aggregate evidence |
| H3 | Do visual/pawpularity signals transfer to adoption difficulty? | Weak / non-overlapping transfer — a "cuteness" ranker would recreate the bias the product exists to remove | Previously computed aggregate evidence |
| H4 | Does personalised donor-targeting ML beat uniform 1:1 matching? | **No.** On the frozen n = 10,017 holdout, no learned or RFM policy beat fixed 1:1 (all Holm-adjusted p = 1.0) → **donor-targeting ML was removed from the product** | Re-demonstrated below on the CC0 microdata; full frozen result previously computed |
| H5 | How should unspent sponsor pools be allocated? | Documented-care allocation with consented reversion and an organisation-rotation penalty, simulated against popularity-first ordering (synthetic, not measured uplift) | Previously computed synthetic evidence |
| H6 | Can a multi-shelter care-duration model produce a useful, honest fundraising target? | Yes, **within limits**: it beats a species × age survival baseline on internal chronological validation, transfers to one external shelter and **fails base-rate calibration on another** → shipped with explicit abstention, sensitivity screening and operator control | **Trained and validated in this notebook** |

**Product decisions that follow from the research:** no donor targeting; no "cuteness" ranking; no model input to eligibility, ranking, matching or funding; any care-duration estimate must show its arithmetic, name its US-shelter data source, abstain when it cannot support a target, and let the operator override.''')

    md('''## 2. PetFinder.my dataset exploration (authorised access only)

The restricted PetFinder.my Adoption Prediction archive is not redistributed. If the competition data is attached through Kaggle's authorised competition source, the cell below computes aggregates (counts and shares only) from `train.csv`; otherwise it displays the previously computed aggregate counts recorded in the project reports. No rows, images, names, descriptions or identifiers are printed or saved.''')

    code(r'''
PF_LABELS = {0: "0: same day", 1: "1: 1-7 days", 2: "2: 8-30 days", 3: "3: 31-90 days", 4: "4: >100 days / not adopted"}
PF_FALLBACK_COUNTS = {0: 410, 1: 3090, 2: 4037, 3: 3259, 4: 4197}
if PF_TRAIN is not None:
    pf = pd.read_csv(PF_TRAIN, usecols=["AdoptionSpeed", "Type"])
    speed_counts = pf["AdoptionSpeed"].value_counts().reindex([0, 1, 2, 3, 4]).fillna(0).astype(int)
    type_counts = {({1: "Dog", 2: "Cat"}.get(int(k), str(k))): int(v) for k, v in pf["Type"].value_counts().items()}
    pf_source = "LIVE aggregate computed from the attached competition train.csv (aggregates only)"
else:
    speed_counts = pd.Series(PF_FALLBACK_COUNTS)
    type_counts = None
    pf_source = "PREVIOUSLY COMPUTED AGGREGATE - restricted PetFinder.my records are not redistributed"

pf_table = pd.DataFrame({"adoption speed interval": [PF_LABELS[i] for i in speed_counts.index],
                         "listings": speed_counts.to_numpy()})
pf_table["share_%"] = (100 * pf_table["listings"] / pf_table["listings"].sum()).round(1)
display(pf_table)
print(pf_source)
print("total listings:", int(pf_table["listings"].sum()), "| type counts:", type_counts)

fig, ax = plt.subplots(figsize=(8.4, 3.2))
colors = ["#0e4d45", "#137a6f", "#2c9a8b", "#d69e2e", "#9b2c2c"]
ax.bar(pf_table["adoption speed interval"], pf_table["listings"], color=colors)
for i, value in enumerate(pf_table["listings"]):
    ax.text(i, value + 70, f"{value:,}\n({pf_table['share_%'].iloc[i]}%)", ha="center", va="bottom", fontsize=8.5)
ax.set_ylabel("Listings")
ax.set_title("PetFinder.my AdoptionSpeed distribution - aggregate view")
ax.set_ylim(0, max(pf_table["listings"]) * 1.18)
plt.tight_layout()
plt.show()
''')

    code(r'''
# Previously computed aggregate evidence (restricted records are not redistributed).
adoption_hist = json.loads(AGG_ADOPTION.read_text())
rows = []
for name in ("baseline_majority", "A1_static_lgbm_ordinal", "A3_snapshot_lgbm_ordinal", "A6_full_with_emb_lgbm_ordinal"):
    h = adoption_hist["models_and_ablations"][name]["holdout"]
    rows.append({"model": name, "holdout n": h.get("n"),
                 "QWK (ordinal)": round(float(h.get("qwk_ordinal", 0.0)), 4),
                 "Class-4 AUROC": round(float(h.get("class4_auroc", 0.0)), 4),
                 "Class-4 Brier": round(float(h.get("class4_brier", 0.0)), 4)})
display(pd.DataFrame(rows))

paw_hist = json.loads(AGG_PAW.read_text())["exp005"]
paw_rows = []
for name, metrics in paw_hist["models"].items():
    if isinstance(metrics, dict) and "holdout" in metrics:
        hold = metrics["holdout"]
        paw_rows.append({"model": name, "holdout n": hold.get("n"),
                         "holdout RMSE": hold.get("rmse"), "Spearman rho": hold.get("spearman_rho")})
paw_table = pd.DataFrame(paw_rows).sort_values("holdout RMSE")
display(paw_table)
print("pre-registered RMSE gate 19.09 passed:", bool(paw_hist["preregistered_rmse_gate_19_09_passed"]),
      "| best model:", paw_hist["best_model_name"])
''')

    md('''**What this shows.** The restricted PetFinder.my data contain useful *research* signal about waiting time, and the paired Pawpularity data show that photo appeal is only weakly predictable (hand-crafted flags did not beat a constant mean). None of it is Malaysian shelter-intake validation, none of it is deployed, and no PetFinder.my-derived weights are shipped. The product uses only the open-data care-duration model trained later in this notebook.''')

    md('''## 3. Donor-matching experiments and the rejection of personalised targeting

Karlan & List (2007) randomised 50,083 prior donors across a control group and 1:1, 2:1 and 3:1 match offers. We ask a product question: **does a rich donor-targeting model beat simply offering the same match to everyone?** The cell below re-runs a compact version on the CC0 microdata; the Phase 0B study used a frozen donor-grouped holdout (n = 10,017) and a larger policy comparison.''')

    code(r'''
import pandas as pd, numpy as np

karlan = pd.read_stata(KARLAN, convert_categoricals=False)
print("Karlan & List (2007) shape:", karlan.shape)
action = np.zeros(len(karlan), dtype=int)
action[(karlan["treatment"] == 1) & (karlan["ratio2"] == 0) & (karlan["ratio3"] == 0)] = 1
action[karlan["ratio2"] == 1] = 2
action[karlan["ratio3"] == 1] = 3
ACTS = ["Control", "Fixed 1:1", "Fixed 2:1", "Fixed 3:1"]
arm_rows = []
for a, name in enumerate(ACTS):
    mask = action == a
    gave = karlan.loc[mask, "gave"].astype(float)
    amount = karlan.loc[mask, "amount"].astype(float)
    se = float(gave.std(ddof=1) / np.sqrt(len(gave)))
    arm_rows.append({"arm": name, "donors": int(mask.sum()),
                     "response %": round(100 * float(gave.mean()), 2),
                     "95% CI +/- pp": round(100 * 1.96 * se, 2),
                     "mean gift (USD)": round(float(amount.mean()), 2)})
arm_table = pd.DataFrame(arm_rows)
display(arm_table)

m1, m0 = action == 1, action == 0
diff = float(karlan.loc[m1, "gave"].mean() - karlan.loc[m0, "gave"].mean())
se = float(np.sqrt(karlan.loc[m1, "gave"].var(ddof=1) / m1.sum() + karlan.loc[m0, "gave"].var(ddof=1) / m0.sum()))
print(f"Fixed 1:1 minus control response: {100 * diff:.2f} pp (95% CI {100 * (diff - 1.96 * se):.2f} to {100 * (diff + 1.96 * se):.2f})")

fig, ax = plt.subplots(figsize=(7.4, 3.0))
rates = np.array([100 * float(karlan.loc[action == a, "gave"].mean()) for a in range(4)])
errs = np.array([100 * 1.96 * float(karlan.loc[action == a, "gave"].std(ddof=1)) / np.sqrt((action == a).sum()) for a in range(4)])
ax.bar(np.arange(4), rates, yerr=errs, capsize=3, color=["#6b7280", "#0e4d45", "#2c9a8b", "#d69e2e"])
ax.set_xticks(np.arange(4), ACTS)
ax.set_ylabel("Response rate (%)")
ax.set_title("Karlan & List (2007) randomised match arms - donor response")
plt.tight_layout()
plt.show()
''')

    code(r'''
# Compact personalised-targeting check on a deterministic 80/20 donor split (seed 42).
FEATURES = ["freq", "years", "year5", "hpa", "ltmedmra", "mrm2", "dormant"]
x = karlan[FEATURES].apply(pd.to_numeric, errors="coerce")
x = x.fillna(x.median())
x["log_freq"] = np.log1p(np.maximum(x["freq"], 0))
x["log_hpa"] = np.log1p(np.maximum(x["hpa"], 0))
x["log_mrm2"] = np.log1p(np.maximum(x["mrm2"], 0))
y_gave = karlan["gave"].to_numpy(dtype=float)
y_amount = karlan["amount"].to_numpy(dtype=float)
rng = np.random.default_rng(SEED)
perm = rng.permutation(len(karlan))
cut = int(0.8 * len(karlan))
train_idx, test_idx = perm[:cut], perm[cut:]
scaler = StandardScaler().fit(x.iloc[train_idx])
clf = LogisticRegression(max_iter=500, random_state=SEED).fit(scaler.transform(x.iloc[train_idx]), y_gave[train_idx])
p_gave = clf.predict_proba(scaler.transform(x.iloc[test_idx]))[:, 1]
positive = train_idx[y_gave[train_idx] == 1]
ridge = Ridge(alpha=1.0).fit(scaler.transform(x.iloc[positive]), y_amount[positive])
expected_amount = p_gave * np.maximum(ridge.predict(scaler.transform(x.iloc[test_idx])), 0.0)
arm_means = pd.Series(y_amount[train_idx]).groupby(action[train_idx]).mean().to_dict()
baseline = np.array([arm_means[a] for a in action[test_idx]])
display(pd.DataFrame([
    {"model": "Arm-mean baseline (training arm mean)", "holdout expected-amount MAE": round(float(np.mean(np.abs(baseline - y_amount[test_idx]))), 4), "holdout response AUROC": None},
    {"model": "Two-part RFM donor model (logistic + ridge)", "holdout expected-amount MAE": round(float(np.mean(np.abs(expected_amount - y_amount[test_idx]))), 4), "holdout response AUROC": round(float(roc_auc_score(y_gave[test_idx], p_gave)), 4)},
]))
print("Deterministic split:", len(train_idx), "train /", len(test_idx), "holdout donors")

causal = json.loads(AGG_CAUSAL.read_text())
holm = pd.DataFrame([
    {"policy vs fixed 1:1": name, "delta $/1k": v["diff_inc_donor_usd_per_1k_vs_1to1"],
     "Holm-adjusted p": v["holm_bonferroni_p"]}
    for name, v in causal["multiple_comparison_vs_fixed_1to1_holdout"].items()])
display(holm)
print("Phase 0B frozen holdout n:", causal["randomization_audit"]["holdout_n"],
      "| max Holm-adjusted p:", max(v["holm_bonferroni_p"] for v in causal["multiple_comparison_vs_fixed_1to1_holdout"].values()))
''')

    md('''**Decision.** Personalised donor targeting does not earn its place: on the frozen holdout no learned or RFM policy beat uniform fixed 1:1 (all Holm-adjusted p = 1.0), and the compact re-demonstration above confirms that a two-part RFM model does not beat simple arm means out of sample. **Donor-targeting ML was removed from the product.** What survived is the consent-based reversion design: unused sponsor pools only help if the sponsor explicitly consents to their reversion to other approved needs (the Phase 0B counterfactual is labelled *estimated* in the write-up).''')

    md('''## 4. External shelter data: licences, acquisition and harmonisation

The Care Runway Planner is trained on **three US public shelter sources whose licences permit redistribution and derived models**:

| Shelter | Licence | Raw redistribution | Role in this notebook |
|---|---|---|---|
| City of Austin Animal Center (TX) | Public domain (`PUBLIC_DOMAIN`) | Included in the dataset snapshot | Training + chronological evaluation |
| City of Long Beach Animal Care Services (CA) | CC BY 4.0 | Included (attribution: City of Long Beach Animal Care Services) | Training + chronological evaluation |
| Louisville Metro Animal Services (KY) | PDDL 1.0 | Included | Training + chronological evaluation |
| Sonoma County Animal Services (CA) | County Terms of Use — no explicit open licence | **Not redistributed** | External evaluation only; aggregate metrics in `pawdividend_agg_*` (previously computed) |
| Dallas Animal Services (TX) | No licence field | **Not redistributed** | External evaluation only; aggregate metrics in `pawdividend_agg_*` (previously computed) |

**Harmonisation contract.** Raw intake/outcome rows were paired chronologically into shelter episodes by `scripts/53_phase6a1_harmonize_shelters.py` (same code used for the deployed model). Each episode has intake-time features only — species, age, mixed-breed, neutered-at-intake, intake type and intake condition — plus length of stay and one competing outcome: **Adoption, Transfer/Other exit, Return to owner, Euthanasia/Died, or Censored**. No names, locations, prices, photos or post-intake fields are used. Protocol windows: Austin fit **intakes < 2020**, evaluate **2021–2022** (2023–2025 reserved/excluded); Long Beach fit **< 2024**, evaluate **2024–2025**; Louisville fit **< 2025**, evaluate **2025–2026H1**. Evaluation cohorts require a complete 84-day follow-up.

The cell below verifies the raw redistribution files' checksums (already checked with the snapshot), reports raw and harmonised counts, checks event definitions and shows the missingness that later drives the sensitivity analysis.''')

    code(r'''
RELEASE_SHELTERS = ("austin", "long_beach", "louisville")
EVENT_TO_CODE = {"Adoption": 1, "Transfer": 2, "Other_Exit": 2, "Return_to_Owner": 3, "Euthanasia_Died": 4, "Censored": 0}
H = 12
HD = 84

episodes = pd.read_parquet(EPISODES)
print("harmonised three-shelter snapshot:", episodes.shape)
RAW_BY_SHELTER = {"austin": [AUSTIN_INTAKES, AUSTIN_OUTCOMES], "long_beach": [LONG_BEACH], "louisville": [LOUISVILLE]}
LICENCES = {"austin": "Public domain", "long_beach": "CC BY 4.0 (City of Long Beach Animal Care Services)",
            "louisville": "PDDL 1.0"}
rows = []
for shelter in RELEASE_SHELTERS:
    sub = episodes[episodes["shelter"] == shelter]
    raw_rows = sum(len(pd.read_csv(path, usecols=[0], low_memory=False)) for path in RAW_BY_SHELTER[shelter])
    fit_sub = sub[sub["period"] == "fit"]
    eval_sub = sub[sub["period"] == "eval"]
    rows.append({"shelter": shelter, "licence": LICENCES[shelter], "raw rows (checked)": int(raw_rows),
                 "harmonised episodes": int(len(sub)), "fit episodes": int(len(fit_sub)), "eval episodes (complete 84d)": int(len(eval_sub)),
                 "fit intake max": str(fit_sub["intake_date"].max())[:10],
                 "eval intake range": f"{str(eval_sub['intake_date'].min())[:10]} -> {str(eval_sub['intake_date'].max())[:10]}"})
dataset_table = pd.DataFrame(rows)
display(dataset_table)

event_summary = (episodes.groupby(["shelter", "event"]).size().unstack(fill_value=0))
display(event_summary)
missing_rows = []
for shelter in RELEASE_SHELTERS:
    sub = episodes[(episodes["shelter"] == shelter) & (episodes["period"] == "fit")]
    missing_rows.append({"shelter": shelter, "fit episodes": int(len(sub)),
                         "age missing %": round(100 * float(sub["age_months"].isna().mean()), 1),
                         "mixed-breed missing %": round(100 * float(sub["is_mixed_breed"].isna().mean()), 1),
                         "neutered missing %": round(100 * float(sub["neutered_at_intake"].isna().mean()), 1),
                         "condition unknown %": round(100 * float((sub["intake_condition_h"].fillna("Unknown") == "Unknown").mean()), 1)})
missingness_table = pd.DataFrame(missing_rows)
display(missingness_table)
print("Sonoma and Dallas raw records are intentionally absent from the snapshot; aggregate external evidence appears in Section 7.")
''')

    md('''## 5. Care Runway release model: training (executed here)

The release candidate is a **weekly discrete-time multiclass competing-risks model**. Each episode contributes one row per week it remains at risk (weeks 0–11, an 84-day horizon); the weekly model predicts five classes — no event, Adoption, Transfer/Other exit, Return to owner, Euthanasia/Died — with a softmax over gradient-boosted trees. The survival curve and cumulative incidence follow from the weekly hazards; expected days are the restricted mean survival time through day 84.

**Frozen protocol (identical to the deployed Phase 6C model):**
- Training data: Austin fit, Long Beach fit, Louisville fit — **180,371 episodes** → 576,667 weekly person-period rows; **equal total weight per shelter**.
- 15 intake-time features + week: species, log age, squared log age, age missing, mixed-breed + missing, neutered + missing, intake type (Stray/Owner_Surrender/Other), intake condition (Normal/Injured/Sick_or_Medical/Other).
- LightGBM: 100 estimators × 5 classes, 15 leaves, learning rate 0.06, min child samples 200, subsample 0.9, colsample 0.9, `random_state = 42`, `deterministic = True`.
- No names, locations, prices, photos or post-intake fields.''')

    code(r'''
def prep_times(frame):
    out = frame.copy()
    event_code = out["event"].map(EVENT_TO_CODE).fillna(0).astype(int).to_numpy()
    los = out["los_days"].to_numpy(dtype=float)
    within = (event_code > 0) & (los < HD)
    event_week = np.where(within, np.minimum(H - 1, np.floor(los / 7.0).astype(int)), 99)
    last_week = np.where(within, event_week, np.minimum(H - 1, np.floor(los / 7.0).astype(int))).astype(int)
    out["event_code"] = event_code
    out["event_week"] = event_week
    out["last_week"] = last_week
    return out


def design_matrix(frame):
    out = pd.DataFrame(index=frame.index)
    age = pd.to_numeric(frame["age_months"], errors="coerce").to_numpy(dtype=float)
    age_clipped = np.clip(np.where(np.isnan(age), 0.0, age), 0.0, 240.0)
    out["cat"] = (frame["animal_type"] == "Cat").astype(np.float32)
    out["log_age"] = np.log1p(age_clipped).astype(np.float32)
    out["log_age_sq"] = (out["log_age"] ** 2).astype(np.float32)
    out["age_missing"] = np.isnan(age).astype(np.float32)
    mixed = pd.to_numeric(frame["is_mixed_breed"], errors="coerce")
    out["mixed"] = mixed.fillna(0).astype(np.float32)
    out["mixed_missing"] = mixed.isna().astype(np.float32)
    neutered = pd.to_numeric(frame["neutered_at_intake"], errors="coerce")
    out["neutered"] = neutered.fillna(0).astype(np.float32)
    out["neutered_missing"] = neutered.isna().astype(np.float32)
    itype = frame["intake_type_h"].fillna("Unknown")
    out["it_stray"] = (itype == "Stray").astype(np.float32)
    out["it_owner"] = (itype == "Owner_Surrender").astype(np.float32)
    out["it_other"] = (itype == "Other").astype(np.float32)
    cond = frame["intake_condition_h"].fillna("Unknown")
    out["cond_normal"] = (cond == "Normal").astype(np.float32)
    out["cond_injured"] = (cond == "Injured").astype(np.float32)
    out["cond_sick"] = (cond == "Sick_or_Medical").astype(np.float32)
    out["cond_other"] = (cond == "Other").astype(np.float32)
    return out


def build_training_arrays(frame):
    frame = prep_times(frame)
    F = design_matrix(frame).to_numpy(dtype=np.float32)
    counts = frame["last_week"].to_numpy(dtype=int) + 1
    idx = np.repeat(np.arange(len(frame)), counts)
    starts = np.repeat(np.cumsum(counts) - counts, counts)
    week = (np.arange(len(idx)) - starts).astype(np.float32)
    X = np.empty((len(idx), F.shape[1] + 1), dtype=np.float32)
    X[:, :-1] = F[idx]
    X[:, -1] = week
    ev = frame["event_code"].to_numpy(dtype=int)
    ew = frame["event_week"].to_numpy(dtype=int)
    ev_rep = np.repeat(ev, counts)
    ew_rep = np.repeat(ew, counts)
    y = np.zeros(len(idx), dtype=np.int8)
    hit = (ev_rep > 0) & (week == ew_rep)
    y[hit] = ev_rep[hit]
    n_shelter = frame["shelter"].value_counts().to_dict()
    weights = frame["shelter"].map(lambda s: 1.0 / n_shelter[s]).to_numpy(dtype=float)
    weights = weights / weights.mean()
    sample_weight = np.repeat(weights, counts).astype(np.float32)
    return X, y, sample_weight


fit_all = episodes[episodes["period"] == "fit"].copy()
eval_all = episodes[episodes["period"] == "eval"].copy()
release_fit = fit_all[fit_all["shelter"].isin(RELEASE_SHELTERS)].copy()
X_train, y_train, sample_weight = build_training_arrays(release_fit)
print("training episodes:", len(release_fit), "| weekly person-period rows:", X_train.shape[0], "| features:", X_train.shape[1])
print("class counts:", dict(zip(*np.unique(y_train, return_counts=True))))

model = LGBMClassifier(objective="multiclass", num_class=5, n_estimators=100, num_leaves=15,
                       learning_rate=0.06, min_child_samples=200, subsample=0.9,
                       colsample_bytree=0.9, random_state=SEED, n_jobs=4, verbosity=-1, deterministic=True)
t0 = time.time()
model.fit(X_train, y_train, sample_weight=sample_weight)
train_seconds = time.time() - t0
feature_names = list(design_matrix(release_fit.head(2)).columns) + ["week"]
print("trees trained:", model.booster_.num_trees(), "| training seconds:", round(train_seconds, 1))
print("feature order:", feature_names)

importance = pd.DataFrame({"feature": feature_names, "gain": model.booster_.feature_importance(importance_type="gain")})
importance = importance.sort_values("gain", ascending=False).head(12).sort_values("gain")
fig, ax = plt.subplots(figsize=(7.4, 3.4))
ax.barh(importance["feature"], importance["gain"], color="#0e4d45")
ax.set_xlabel("LightGBM gain")
ax.set_title("Care Runway model - top feature contributions")
plt.tight_layout()
plt.show()
''')

    md('''## 6. Chronological validation and statistical baselines (executed here)

Evaluation is **chronological**: the model is trained only on earlier fit windows and scored on later intake windows in the same shelters, restricted to episodes with complete 84-day follow-up. Two statistical baselines use the same fit data: a **pooled three-shelter Aalen–Johansen** estimator and a **domain-local Aalen–Johansen** estimator of weekly cause-specific hazards by species × age band. Metrics focus on what the product needs: adoption discrimination and calibration, **care-duration error**, interval coverage (central 80% = q10–q90), **80th-percentile target coverage** (share of durations at or below q80 — different from the central interval), shortfall/excess days and quantile (pinball) loss.''')

    code(r'''
def predict_probs_weeks(model_, frame):
    F = design_matrix(frame).to_numpy(dtype=np.float32)
    n = len(frame)
    probs = np.zeros((n, H, 5), dtype=float)
    for k in range(H):
        Xk = np.empty((n, F.shape[1] + 1), dtype=np.float32)
        Xk[:, :-1] = F
        Xk[:, -1] = k
        probs[:, k, :] = model_.predict_proba(Xk)
    return probs


def cif_from_probs(probs):
    n = probs.shape[0]
    cif = np.zeros((n, H, 5), dtype=float)
    survival = np.ones((n, H), dtype=float)
    alive = np.ones(n)
    for k in range(H):
        survival[:, k] = alive
        if k:
            cif[:, k, :] = cif[:, k - 1, :]
        cif[:, k, 1:] += alive[:, None] * probs[:, k, 1:]
        alive = alive * probs[:, k, 0]
    return cif, survival


def hazard_table(frame):
    f = prep_times(frame)
    ev = f["event_code"].to_numpy()
    ew = f["event_week"].to_numpy()
    lw = f["last_week"].to_numpy()
    haz = np.zeros((H, 5), dtype=float)
    for k in range(H):
        denom = max(1.0, float((lw >= k).sum()))
        for cause in (1, 2, 3, 4):
            haz[k, cause] = float(((ew == k) & (ev == cause)).sum() / denom)
        haz[k, 0] = max(0.001, 1.0 - haz[k, 1:].sum())
    return haz


def cif_from_haz(haz):
    cif = np.zeros((H, 5), dtype=float)
    survival = np.ones(H, dtype=float)
    alive = 1.0
    for k in range(H):
        survival[k] = alive
        if k:
            cif[k] = cif[k - 1].copy()
        cif[k, 1:] += alive * haz[k, 1:]
        alive *= haz[k, 0]
    return cif, survival


def aj_table(frame, min_group=100):
    overall = cif_from_haz(hazard_table(frame))
    groups = {}
    for key, sub in frame.groupby(["animal_type", "age_band"]):
        if len(sub) >= min_group:
            groups[key] = cif_from_haz(hazard_table(sub))
    return {"overall": overall, "groups": groups}


def curves_from_aj(table, eval_frame):
    n = len(eval_frame)
    cif = np.zeros((n, H, 5), dtype=float)
    survival = np.ones((n, H), dtype=float)
    overall_cif, overall_survival = table["overall"]
    keys = list(zip(eval_frame["animal_type"].tolist(), eval_frame["age_band"].tolist()))
    for i, key in enumerate(keys):
        c, s = table["groups"].get(key, (overall_cif, overall_survival))
        cif[i] = c
        survival[i] = s
    return cif, survival


def qbounds(cif, quantile):
    cumulative = cif[:, :, 1:].sum(axis=2)
    reached = cumulative >= quantile
    idx = np.argmax(reached, axis=1)
    none = ~reached.any(axis=1)
    return np.where(none, 0.0, 7.0 * idx), np.where(none, 84.0, 7.0 * (idx + 1))


def pinball(observed, predicted, tau):
    delta = observed - predicted
    return float(np.mean(np.maximum(tau * delta, (tau - 1.0) * delta)))


def evaluate(eval_frame, cif, survival):
    ev = eval_frame["event"].map(EVENT_TO_CODE).fillna(0).astype(int).to_numpy()
    los = eval_frame["los_days"].to_numpy(dtype=float)
    obs = np.minimum(los, 84.0)
    out = {"n": int(len(eval_frame)), "adoption": {}}
    for horizon in (4, 8, 12):
        y = ((ev == 1) & (los < 7 * horizon)).astype(int)
        prob = cif[:, horizon - 1, 1]
        out["adoption"]["day_%d" % (7 * horizon)] = {
            "brier": round(float(brier_score_loss(y, prob)), 4),
            "auroc": round(float(roc_auc_score(y, prob)), 4) if len(np.unique(y)) == 2 else None,
            "mean_pred": round(float(prob.mean()), 4), "observed": round(float(y.mean()), 4)}
    other_prob = cif[:, 11, 2:5].sum(axis=1)
    y_other = (((ev >= 2) & (ev <= 4)) & (los < 84)).astype(int)
    out["other_exit_84"] = {"brier": round(float(brier_score_loss(y_other, other_prob)), 4),
                            "auroc": round(float(roc_auc_score(y_other, other_prob)), 4)}
    pred_days = 7.0 * survival.sum(axis=1)
    out["duration"] = {"observed_mean": round(float(obs.mean()), 2),
                       "predicted_mean": round(float(pred_days.mean()), 2),
                       "mae": round(float(np.mean(np.abs(pred_days - obs))), 2),
                       "bias": round(float(pred_days.mean() - obs.mean()), 2)}
    lo10, _ = qbounds(cif, 0.10)
    _, hi90 = qbounds(cif, 0.90)
    lo25, _ = qbounds(cif, 0.25)
    _, hi75 = qbounds(cif, 0.75)
    _, hi80 = qbounds(cif, 0.80)
    out["coverage"] = {
        "central_80_q10_q90": round(float(np.mean((obs >= lo10) & (obs <= hi90))), 4),
        "central_50_q25_q75": round(float(np.mean((obs >= lo25) & (obs <= hi75))), 4),
        "target_80_at_or_below_q80": round(float(np.mean(obs <= hi80)), 4)}
    out["target"] = {
        "shortfall_rate": round(float(np.mean(obs > hi80)), 4),
        "mean_shortfall_days": round(float(np.maximum(0.0, obs - hi80).mean()), 2),
        "mean_excess_requested_days": round(float(np.maximum(0.0, hi80 - obs).mean()), 2),
        "pinball_q80": round(pinball(obs, hi80, 0.80), 4)}
    out["pinball"] = {"q%02d" % int(t * 100): round(pinball(obs, qbounds(cif, t)[1], t), 4)
                     for t in (0.10, 0.25, 0.50, 0.75, 0.80, 0.90)}
    by_species = {}
    for species in ("Dog", "Cat"):
        mask = (eval_frame["animal_type"] == species).to_numpy()
        if mask.sum() == 0:
            continue
        y = ((ev == 1) & (los < 84))[mask].astype(int)
        prob = cif[mask, 11, 1]
        by_species[species] = {
            "n": int(mask.sum()),
            "adoption_brier": round(float(brier_score_loss(y, prob)), 4),
            "adoption_auroc": round(float(roc_auc_score(y, prob)), 4),
            "adoption_mean_pred": round(float(prob.mean()), 4),
            "adoption_observed": round(float(y.mean()), 4),
            "target_80_coverage": round(float(np.mean(obs[mask] <= hi80[mask])), 4),
            "duration_bias_days": round(float(pred_days[mask].mean() - obs[mask].mean()), 2)}
    out["by_species"] = by_species
    return out
''')

    code(r'''
aj_pooled3 = aj_table(release_fit)
aj_local = {shelter: aj_table(fit_all[fit_all["shelter"] == shelter]) for shelter in RELEASE_SHELTERS}

results = {}
for shelter in RELEASE_SHELTERS:
    ev = eval_all[eval_all["shelter"] == shelter].copy()
    cif_m, surv_m = cif_from_probs(predict_probs_weeks(model, ev))
    cif_p, surv_p = curves_from_aj(aj_pooled3, ev)
    cif_l, surv_l = curves_from_aj(aj_local[shelter], ev)
    results[shelter] = {
        "release_model": evaluate(ev, cif_m, surv_m),
        "pooled3_aj_baseline": evaluate(ev, cif_p, surv_p),
        "local_aj_baseline": evaluate(ev, cif_l, surv_l)}

MODEL_LABELS = {"release_model": "Release candidate", "pooled3_aj_baseline": "Pooled 3-shelter AJ",
                "local_aj_baseline": "Domain-local AJ"}
macro_rows = []
for key, label in MODEL_LABELS.items():
    rows_ = [results[s][key] for s in RELEASE_SHELTERS]
    macro_rows.append({
        "model": label,
        "adoption Brier 84d": round(float(np.mean([r["adoption"]["day_84"]["brier"] for r in rows_])), 4),
        "adoption AUROC 84d": round(float(np.mean([r["adoption"]["day_84"]["auroc"] for r in rows_])), 4),
        "duration MAE (days)": round(float(np.mean([r["duration"]["mae"] for r in rows_])), 4),
        "central-80 coverage": round(float(np.mean([r["coverage"]["central_80_q10_q90"] for r in rows_])), 4),
        "target-80 coverage": round(float(np.mean([r["coverage"]["target_80_at_or_below_q80"] for r in rows_])), 4),
        "shortfall rate": round(float(np.mean([r["target"]["shortfall_rate"] for r in rows_])), 4),
        "pinball q80": round(float(np.mean([r["target"]["pinball_q80"] for r in rows_])), 4)})
macro_table = pd.DataFrame(macro_rows)
display(macro_table)

per_shelter = []
for shelter in RELEASE_SHELTERS:
    r = results[shelter]["release_model"]
    per_shelter.append({"shelter": shelter, "n eval": r["n"],
                        "adoption Brier 84d": r["adoption"]["day_84"]["brier"],
                        "adoption AUROC 84d": r["adoption"]["day_84"]["auroc"],
                        "pred / obs adoption": f"{r['adoption']['day_84']['mean_pred']:.3f} / {r['adoption']['day_84']['observed']:.3f}",
                        "duration MAE": r["duration"]["mae"], "duration bias": r["duration"]["bias"],
                        "target-80 coverage": r["coverage"]["target_80_at_or_below_q80"],
                        "pinball q80": r["target"]["pinball_q80"]})
display(pd.DataFrame(per_shelter))

species_rows = []
for shelter in RELEASE_SHELTERS:
    for species, metrics in results[shelter]["release_model"]["by_species"].items():
        species_rows.append({"shelter": shelter, "species": species, **metrics})
display(pd.DataFrame(species_rows))
''')

    code(r'''
# Compare reproduced metrics with the recorded Phase 6B evidence and the deployed artifact.
stored = json.loads(AGG_RELEASE.read_text())["internal_chronological"]
discrepancies = []
for shelter in RELEASE_SHELTERS:
    got = results[shelter]["release_model"]
    ref = stored[shelter]["models"]["release_candidate"]
    discrepancies.append({
        "shelter": shelter,
        "brier_84_abs_diff": abs(got["adoption"]["day_84"]["brier"] - ref["adoption"]["day_84"]["brier"]),
        "auroc_84_abs_diff": abs(got["adoption"]["day_84"]["auroc"] - ref["adoption"]["day_84"]["auroc"]),
        "duration_mae_abs_diff": abs(got["duration"]["mae"] - ref["care_duration_days"]["mean_abs_error"]),
        "central80_abs_diff": abs(got["coverage"]["central_80_q10_q90"] - ref["quantile_coverage"]["central_80_interval_q10_q90"]),
        "target80_abs_diff": abs(got["coverage"]["target_80_at_or_below_q80"] - ref["quantile_coverage"]["target_80_at_or_below_q80"]),
        "pinball80_abs_diff": abs(got["target"]["pinball_q80"] - ref["target_80"]["pinball_loss_q80"])})
discrepancy_table = pd.DataFrame(discrepancies)
display(discrepancy_table)
max_discrepancy = float(discrepancy_table.drop(columns="shelter").to_numpy().max())
print("max absolute discrepancy between reproduced and recorded Phase 6B metrics:", max_discrepancy)
print("Interpretation: 0.0 means the notebook retrains the identical deployed model; small differences could only come from a different LightGBM version on the execution host.")
assert max_discrepancy < 0.002, "Reproduced metrics differ materially from the recorded deployed evidence"
''')

    code(r'''
labels = [MODEL_LABELS[k] for k in MODEL_LABELS]
metric_specs = [("adoption Brier 84d", "Adoption Brier, 84 days (lower better)", "#0e4d45"),
                ("adoption AUROC 84d", "Adoption AUROC, 84 days (higher better)", "#2c9a8b"),
                ("duration MAE (days)", "Care-duration MAE, days (lower better)", "#d69e2e"),
                ("pinball q80", "Pinball loss q80 (lower better)", "#9b2c2c")]
fig, axes = plt.subplots(1, 4, figsize=(13.0, 3.1))
for ax, (column, title, colour) in zip(axes, metric_specs):
    values = macro_table[column].to_numpy()
    ax.bar(labels, values, color=[color_colour for color_colour in (colour, "#9ca3af", "#cbd5e1")])
    for i, value in enumerate(values):
        ax.text(i, value, f"{value:.3f}" if value < 10 else f"{value:.1f}", ha="center", va="bottom", fontsize=8)
    ax.set_title(title, fontsize=9.5)
    ax.tick_params(axis="x", rotation=18)
    ax.set_ylim(0, max(values) * 1.22)
plt.suptitle("Chronological validation - macro average across Austin, Long Beach and Louisville", y=1.03, fontsize=11)
plt.tight_layout()
plt.show()

fig, ax = plt.subplots(figsize=(8.2, 3.2))
xpos = np.arange(len(labels))
ax.bar(xpos - 0.18, macro_table["central-80 coverage"], width=0.36, label="Central 80% interval (q10-q90)", color="#0e4d45")
ax.bar(xpos + 0.18, macro_table["target-80 coverage"], width=0.36, label="80th-percentile target coverage (<= q80)", color="#d69e2e")
ax.axhline(0.80, color="#9b2c2c", linestyle="--", linewidth=1, label="Nominal 0.80")
ax.set_xticks(xpos, labels)
ax.set_ylim(0, 1.05)
ax.set_ylabel("Coverage")
ax.set_title("Two different coverage statistics (do not conflate)")
ax.legend(loc="lower right", frameon=False)
plt.tight_layout()
plt.show()
''')

    md('''**Reading the validation honestly.** On internal chronological windows the release candidate clearly beats both baselines on discrimination and duration error (adoption Brier ≈ 0.174 vs ≈ 0.232; AUROC ≈ 0.815 vs ≈ 0.576; duration MAE ≈ 16.9 vs ≈ 21.7 days), and the 80th-percentile target covers about 82% of outcomes (shortfall ≈ 18%). The central 80% interval covers about 91% — the interval is somewhat wide, and it is a different statistic from the 80th-percentile target. Per-shelter and per-species tables show where calibration is weaker (for example Austin adoption is under-predicted). None of this is Malaysian validation.''')

    md('''## 7. External-domain performance, calibration failure, missingness and honest error analysis

**External domains — previously computed aggregate evidence.** Sonoma County and Dallas were used as external evaluation domains on the owner's machine; their raw records are **not redistributed** (licence reasons in Section 4). The table below is loaded from the public aggregate artifact `phase6b_release_candidate.json` and must not be mistaken for something recomputed here. To reproduce it lawfully: download the Sonoma or Dallas open-data CSV under its own terms and run `scripts/59_phase6b_ablations_temporal.py` locally.

**Missingness is a shelter fingerprint.** Some fields are structurally absent in some shelters (Long Beach has no breed field; Louisville has no age or condition field). That means a missingness indicator can act as a shelter identifier, and the model responds to it. The cells below quantify this on the harmonised snapshot and show what the shipped product does about it: **abstain from a model target on low information, screen partial profiles for material sensitivity (>20% or unreached quantile → manual target), never impute silently, and let the operator supply their own cost and target.**''')

    code(r'''
release_agg = json.loads(AGG_RELEASE.read_text())
ext_rows = []
for domain in ("sonoma", "dallas"):
    entry = release_agg["external_evaluation"][domain]
    d = entry["models"]["release_candidate"]
    ext_rows.append({"domain (previously computed)": domain.title(), "n eval": entry["n_eval"],
                     "adoption Brier 84d": d["adoption"]["day_84"]["brier"],
                     "adoption AUROC 84d": d["adoption"]["day_84"]["auroc"],
                     "adoption pred / obs": f"{d['adoption']['day_84']['mean_pred']:.3f} / {d['adoption']['day_84']['observed']:.3f}",
                     "duration MAE": d["care_duration_days"]["mean_abs_error"],
                     "duration bias": d["care_duration_days"]["bias_pred_minus_obs"],
                     "target-80 coverage": d["quantile_coverage"]["target_80_at_or_below_q80"]})
display(pd.DataFrame(ext_rows))
print("Note: Sonoma used a Terms-of-Use dataset; Dallas has no licence field. Aggregates only; raw records are not in this dataset.")

# Missingness-identity screen on the harmonised snapshot (executed here).
rule_prediction = np.where(release_fit["is_mixed_breed"].isna(), "long_beach",
                           np.where(release_fit["age_months"].isna(), "louisville", "austin"))
print("simple missingness rule accuracy:", round(float((rule_prediction == release_fit["shelter"].to_numpy()).mean()), 4))

fig, ax = plt.subplots(figsize=(8.2, 3.1))
xpos = np.arange(3)
width = 0.36
ax.bar(xpos - width / 2, missingness_table["age missing %"], width, label="Age missing %", color="#0e4d45")
ax.bar(xpos + width / 2, missingness_table["mixed-breed missing %"], width, label="Mixed-breed missing %", color="#d69e2e")
ax.set_xticks(xpos, missingness_table["shelter"])
ax.set_ylabel("Share of fit episodes (%)")
ax.set_title("Missingness differs sharply by shelter - a potential shortcut signal")
ax.legend(frameon=False)
plt.tight_layout()
plt.show()
''')

    code(r'''
def quantile_from_cum(cumulative_exit, q):
    for week, value in enumerate(cumulative_exit):
        if value >= q:
            return 7 * (week + 1), True
    return None, False


def profile_row(species, age, mixed, neutered, itype, cond):
    return pd.DataFrame([{"animal_type": species, "age_months": age, "is_mixed_breed": mixed,
                          "neutered_at_intake": neutered,
                          "intake_type_h": itype if itype else "Unknown",
                          "intake_condition_h": cond if cond else "Unknown"}])


def profile_summary(species="Dog", age=24.0, mixed=True, neutered=True, itype="Stray", cond="Normal"):
    row = profile_row(species, age, mixed, neutered, itype, cond)
    cif, survival = cif_from_probs(predict_probs_weeks(model, row))
    cumulative_exit = cif[0, :, 1:].sum(axis=1)
    p80, reached80 = quantile_from_cum(cumulative_exit, 0.80)
    return {"adoption_84": round(float(cif[0, 11, 1]), 4),
            "expected_days": round(float(7 * survival.sum()), 2),
            "p80_days": p80, "p80_reached": reached80}


sensitivity_rows = []
for label, kwargs in [
    ("All inputs present", dict()),
    ("Age forced missing", dict(age=None)),
    ("Mixed-breed forced missing", dict(mixed=None)),
    ("Neutered forced missing", dict(neutered=None)),
    ("Condition forced unknown", dict(cond=None)),
    ("Intake type forced unknown", dict(itype=None)),
    ("All optional inputs unknown", dict(age=None, mixed=None, neutered=None, itype=None, cond=None)),
]:
    sensitivity_rows.append({"profile": label, **profile_summary(**kwargs)})
sensitivity_table = pd.DataFrame(sensitivity_rows)
display(sensitivity_table)
print("Fixed profile: Dog, 24 months, stray, normal. Values show how strongly the model responds to missingness.")


def scenario_frame(frame, scenario):
    out = frame.copy()
    if scenario in {"age_missing_forced", "all_optional_unknown"}:
        out["age_months"] = np.nan
    if scenario in {"mixed_missing_forced", "all_optional_unknown"}:
        out["is_mixed_breed"] = np.nan
    if scenario in {"neutered_missing_forced", "all_optional_unknown"}:
        out["neutered_at_intake"] = np.nan
    if scenario in {"condition_unknown_forced", "all_optional_unknown"}:
        out["intake_condition_h"] = "Unknown"
    if scenario in {"intake_type_unknown_forced", "all_optional_unknown"}:
        out["intake_type_h"] = "Unknown"
    return out


robust_rows = []
for scenario in ("observed_inputs", "age_missing_forced", "mixed_missing_forced", "neutered_missing_forced",
                 "condition_unknown_forced", "intake_type_unknown_forced", "all_optional_unknown"):
    frame = scenario_frame(eval_all, scenario)
    metric = evaluate(frame, *cif_from_probs(predict_probs_weeks(model, frame)))
    robust_rows.append({"scenario": scenario,
                        "adoption Brier 84d": metric["adoption"]["day_84"]["brier"],
                        "adoption AUROC 84d": metric["adoption"]["day_84"]["auroc"],
                        "pred / obs adoption": f"{metric['adoption']['day_84']['mean_pred']:.3f} / {metric['adoption']['day_84']['observed']:.3f}",
                        "duration MAE": metric["duration"]["mae"],
                        "target-80 coverage": metric["coverage"]["target_80_at_or_below_q80"],
                        "pinball q80": metric["target"]["pinball_q80"]})
robust_table = pd.DataFrame(robust_rows)
display(robust_table)

fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.2))
axes[0].bar(robust_table["scenario"], robust_table["adoption Brier 84d"], color="#0e4d45")
axes[0].set_title("Adoption Brier by input scenario")
axes[1].bar(robust_table["scenario"], robust_table["adoption AUROC 84d"], color="#2c9a8b")
axes[1].set_title("Adoption AUROC by input scenario")
for ax in axes:
    ax.tick_params(axis="x", rotation=35, labelsize=7.5)
plt.tight_layout()
plt.show()
''')

    md('''**What the missingness analysis shows.** Missingness alone recovers the shelter with ≈100% accuracy on the fit data, and forcing optional inputs to be missing degrades discrimination (all-optional-unknown is close to uninformative). This is why the shipped planner does **not** silently fill in characteristics and does not produce an actionable target for low-information or materially sensitive profiles. A reduced common-feature model was also evaluated in Phase 6B (internal Brier ≈ 0.223 / AUROC ≈ 0.700 — weaker than the full model) and a temporally aligned leave-one-shelter-out check was run; both remain documented previously computed evidence in `pawdividend_agg_phase6b_ablation_and_temporal.json`.''')

    md('''## 8. Compact export and numerical parity (executed here)

The deployed model ships as compact JSON trees scored in pure Python — no LightGBM, ONNX or model server at inference. Here we export the model **trained above** to the same compact representation, verify it against LightGBM, and compare it numerically with the deployed Phase 6C artifact (which is included in the dataset).''')

    code(r'''
def _flatten_tree(node, nodes):
    index = len(nodes)
    nodes.append(None)
    if "leaf_value" in node:
        nodes[index] = [-1, 0.0, -1, -1, round(float(node["leaf_value"]), 8)]
    else:
        left = _flatten_tree(node["left_child"], nodes)
        right = _flatten_tree(node["right_child"], nodes)
        nodes[index] = [int(node["split_feature"]), round(float(node["threshold"]), 6), left, right, 0.0]
    return index


dump = model.booster_.dump_model()
num_class = int(dump.get("num_class", 5))
trees_by_class = [[] for _ in range(num_class)]
for info in dump["tree_info"]:
    nodes = []
    _flatten_tree(info["tree_structure"], nodes)
    trees_by_class[int(info["tree_index"]) % num_class].append(nodes)
compact_payload = {"trees_by_class": trees_by_class}
compact_bytes = len(json.dumps(compact_payload, separators=(",", ":")).encode("utf-8"))
print("compact trees per class:", [len(t) for t in trees_by_class], "| serialized bytes:", compact_bytes)


def planner_features(species, age_months, is_mixed_breed, is_neutered, intake_type, intake_condition, week):
    cat = 1.0 if species == "Cat" else 0.0
    if age_months is None:
        age_value, age_missing = 0.0, 1.0
    else:
        age_value, age_missing = min(max(float(age_months), 0.0), 240.0), 0.0
    log_age = math.log1p(age_value)
    mixed = 0.0 if is_mixed_breed is None else float(bool(is_mixed_breed))
    mixed_missing = 1.0 if is_mixed_breed is None else 0.0
    neutered = 0.0 if is_neutered is None else float(bool(is_neutered))
    neutered_missing = 1.0 if is_neutered is None else 0.0
    itype = intake_type or ""
    cond = intake_condition or ""
    return [cat, log_age, log_age * log_age, age_missing, mixed, mixed_missing,
            neutered, neutered_missing, float(itype == "Stray"), float(itype == "Owner_Surrender"),
            float(itype == "Other"), float(cond == "Normal"), float(cond == "Injured"),
            float(cond == "Sick_or_Medical"), float(cond == "Other"), float(week)]


def softmax_row(scores):
    peak = max(scores)
    exps = [math.exp(score - peak) for score in scores]
    total = sum(exps)
    return [value / total for value in exps]


def tree_leaf(nodes, values):
    index = 0
    while True:
        node = nodes[index]
        if node[0] < 0:
            return float(node[4])
        index = int(node[2]) if values[int(node[0])] <= float(node[1]) else int(node[3])


def compact_probs(trees, species, age, mixed, neutered, itype, cond):
    weekly = []
    for week in range(H):
        values = planner_features(species, age, mixed, neutered, itype, cond, week)
        scores = [sum(tree_leaf(tree, values) for tree in class_trees) for class_trees in trees]
        weekly.append(softmax_row(scores))
    return weekly


def row_to_profile(row):
    return dict(
        species=row["animal_type"],
        age=None if pd.isna(row["age_months"]) else float(row["age_months"]),
        mixed=None if pd.isna(row["is_mixed_breed"]) else bool(row["is_mixed_breed"]),
        neutered=None if pd.isna(row["neutered_at_intake"]) else bool(row["neutered_at_intake"]),
        itype=row["intake_type_h"] if row["intake_type_h"] in ("Stray", "Owner_Surrender", "Other") else None,
        cond=row["intake_condition_h"] if row["intake_condition_h"] in ("Normal", "Injured", "Sick_or_Medical", "Other") else None)


sample = eval_all.sample(300, random_state=7)
lgbm_probs = predict_probs_weeks(model, sample)
max_lightgbm_diff = 0.0
for i, (_, row) in enumerate(sample.iterrows()):
    weekly = compact_probs(trees_by_class, **row_to_profile(row))
    max_lightgbm_diff = max(max_lightgbm_diff, float(np.max(np.abs(np.asarray(weekly) - lgbm_probs[i]))))


deployed = json.loads(DEPLOYED_MODEL.read_text())
deployed_trees = deployed["trees_by_class"]
max_deployed_diff = 0.0
for _, row in sample.head(120).iterrows():
    profile = row_to_profile(row)
    retrained_weekly = np.asarray(compact_probs(trees_by_class, **profile))
    deployed_weekly = np.asarray(compact_probs(deployed_trees, **profile))
    max_deployed_diff = max(max_deployed_diff, float(np.max(np.abs(retrained_weekly - deployed_weekly))))

t0 = time.perf_counter()
benchmark_profiles = [row_to_profile(row) for _, row in sample.head(40).iterrows()]
for profile in benchmark_profiles:
    compact_probs(trees_by_class, **profile)
elapsed = time.perf_counter() - t0
print("pure-Python vs LightGBM max abs probability difference:", round(max_lightgbm_diff, 10))
print("retrained compact model vs deployed Phase 6C artifact max abs probability difference:", round(max_deployed_diff, 10))
print("pure-Python scoring: %.2f ms per profile (40 profiles)" % (1000 * elapsed / len(benchmark_profiles)))
print("deployed artifact bytes:", DEPLOYED_MODEL.stat().st_size, "| schema:", deployed.get("schema"))
''')

    md('''## 9. Fundraising-target calculation, uncertainty handling, abstention and manual budgeting (executed here)

How the planner turns an estimate into a suggested target:

1. The pure-Python scorer reads weekly probabilities from the compact trees trained in Section 5 (it matches the deployed artifact to numerical precision — Section 8).
2. Cumulative incidence gives the probability of adoption and of any exit by day 7/28/56/84. **Expected days** is the restricted mean survival time through the 84-day horizon. Quantile day estimates (median, 80th, 90th percentile) are upper weekly boundaries; **a quantile not reached inside 84 days is `None`/not reached — never an “exit at day 84”.**
3. The **suggested target = chosen quantile days × the operator's own daily cost**, rounded to the nearest currency unit (e.g. 21 days × RM 25.00/day = RM 525.00). The operator may accept, edit or ignore it. The planner never sets eligibility, priority, ranking, matching or funding.
4. **Uncertainty handling:** low-information profiles (3+ optional inputs unknown) produce **no model target** and offer manual budgeting (operator-selected care days × daily cost). Partially complete profiles are screened over plausible alternative values for the missing inputs; if the typical or conservative target range exceeds **20%** around its midpoint, or an alternative quantile is unreached, a **manual target is required**. Unknown inputs are never imputed.
5. A shelter exit — especially a **transfer** — does not necessarily end all care obligations; the model estimates duration **from intake**, not remaining care time for an animal already in care.''')

    code(r'''
import itertools

SENSITIVITY_THRESHOLD = 0.20
ALT_GRID = {"age": (6.0, 24.0, 72.0), "mixed": (True, False), "neutered": (True, False),
            "itype": ("Stray", "Owner_Surrender", "Other"), "cond": ("Normal", "Injured", "Sick_or_Medical")}


def curve_summary(trees, species, age, mixed, neutered, itype, cond):
    weekly = compact_probs(trees, species, age, mixed, neutered, itype, cond)
    cumulative = [[0.0] * 5 for _ in range(H)]
    survival = []
    alive = 1.0
    for week, row in enumerate(weekly):
        survival.append(alive)
        if week:
            cumulative[week] = list(cumulative[week - 1])
        for cause in range(1, 5):
            cumulative[week][cause] += alive * row[cause]
        alive *= row[0]
    cumulative_exit = [sum(cumulative[w][1:]) for w in range(H)]
    return {"adoption_by_day": {"day_7": round(cumulative[0][1], 4), "day_28": round(cumulative[3][1], 4),
                               "day_56": round(cumulative[7][1], 4), "day_84": round(cumulative[-1][1], 4)},
            "other_exit_by_84": round(sum(cumulative[-1][2:5]), 4),
            "expected_days": round(7.0 * sum(survival), 2),
            "q": {tau: quantile_from_cum(cumulative_exit, tau) for tau in (0.5, 0.8, 0.9)}}


def money_target(days, daily_cost_cents):
    if days is None:
        return None
    return max(100, int(round(days * daily_cost_cents / 100.0)) * 100)


def spread(values):
    if not values:
        return {"min": None, "max": None, "relative_span": None}
    low, high = min(values), max(values)
    midpoint = (low + high) / 2.0
    return {"min": low, "max": high, "relative_span": round((high - low) / midpoint, 3) if midpoint > 0 else None}


def plan_target(trees, species, age, mixed, neutered, itype, cond, daily_cost_cents=2500,
                scenario="typical", manual_care_days=None):
    base = curve_summary(trees, species, age, mixed, neutered, itype, cond)
    p80, r80 = base["q"][0.8]
    p90, r90 = base["q"][0.9]
    typical = money_target(p80, daily_cost_cents)
    conservative = money_target(p90, daily_cost_cents)
    unknown = [name for name, value in (("age", age), ("mixed", mixed), ("neutered", neutered),
                                        ("itype", itype), ("cond", cond)) if value is None]
    completeness = "complete" if not unknown else ("partial" if len(unknown) <= 2 else "low_information")
    decision, reason, sensitivity = "recommended", None, None
    if completeness == "low_information":
        decision = "manual_required"
        reason = "Low-information profile: too many optional inputs unknown for an actionable model target."
    elif completeness == "partial":
        base_kwargs = {"age": age, "mixed": mixed, "neutered": neutered, "itype": itype, "cond": cond}
        typ_vals = [] if typical is None else [typical]
        cons_vals = [] if conservative is None else [conservative]
        unreached = (typical is None) or (conservative is None)
        for combo in itertools.product(*(ALT_GRID[name] for name in unknown)):
            kwargs = dict(base_kwargs)
            kwargs.update(dict(zip(unknown, combo)))
            summary = curve_summary(trees, species, kwargs["age"], kwargs["mixed"], kwargs["neutered"],
                                    kwargs["itype"], kwargs["cond"])
            alt_typical = money_target(summary["q"][0.8][0], daily_cost_cents)
            alt_conservative = money_target(summary["q"][0.9][0], daily_cost_cents)
            if alt_typical is None:
                unreached = True
            else:
                typ_vals.append(alt_typical)
            if alt_conservative is None:
                unreached = True
            else:
                cons_vals.append(alt_conservative)
        typ_spread, cons_spread = spread(typ_vals), spread(cons_vals)
        material = bool(unreached
                        or (typ_spread["relative_span"] or 0) > SENSITIVITY_THRESHOLD
                        or (cons_spread["relative_span"] or 0) > SENSITIVITY_THRESHOLD)
        sensitivity = {"missing_inputs": unknown, "typical_target_cents": typ_spread,
                       "conservative_target_cents": cons_spread, "any_quantile_unreached": unreached,
                       "material": material}
        if material:
            decision = "manual_required"
            reason = ("Sensitivity to missing inputs is material (>20% typical or conservative range, "
                      "or an unreached quantile); manual target selection required.")
    suggested_days, suggested = None, None
    if decision == "recommended":
        chosen, reached = (p90, r90) if scenario == "conservative" else (p80, r80)
        if chosen is None or not reached:
            decision = "manual_required"
            reason = "Selected quantile not reached within the modelled 84-day horizon."
        else:
            suggested_days, suggested = chosen, money_target(chosen, daily_cost_cents)
    return {"input_completeness": completeness, "target_decision": decision, "abstention_reason": reason,
            "suggested_days": suggested_days, "suggested_target_cents": suggested,
            "typical_target_cents": typical if decision == "recommended" else None,
            "conservative_target_cents": conservative if decision == "recommended" else None,
            "p80_days": p80, "p80_reached": r80, "p90_days": p90, "p90_reached": r90,
            "expected_days": base["expected_days"], "adoption_by_day": base["adoption_by_day"],
            "sensitivity": sensitivity,
            "manual_budget_target_cents": None if manual_care_days is None else int(manual_care_days) * daily_cost_cents}


PROFILES = [
    ("Complete: Dog 24mo, mixed, neutered, stray, normal", dict(species="Dog", age=24.0, mixed=True, neutered=True, itype="Stray", cond="Normal")),
    ("Partial (mild): neutered unknown", dict(species="Dog", age=24.0, mixed=True, neutered=None, itype="Stray", cond="Normal")),
    ("Partial (material): mixed + neutered unknown", dict(species="Dog", age=24.0, mixed=None, neutered=None, itype="Stray", cond="Normal")),
    ("Low information: only species Dog", dict(species="Dog", age=None, mixed=None, neutered=None, itype=None, cond=None)),
    ("Horizon-limited: Dog 0mo, stray, other condition", dict(species="Dog", age=0.0, mixed=True, neutered=True, itype="Stray", cond="Other")),
]
planner_rows = []
for label, kwargs in PROFILES:
    result = plan_target(trees_by_class, **kwargs, daily_cost_cents=2500, scenario="typical", manual_care_days=30)
    planner_rows.append({"profile": label, "inputs": result["input_completeness"], "decision": result["target_decision"],
                         "expected days": result["expected_days"],
                         "p80 days": result["p80_days"], "p80 reached": result["p80_reached"],
                         "p90 days": result["p90_days"], "p90 reached": result["p90_reached"],
                         "suggested target (cents)": result["suggested_target_cents"],
                         "manual 30d budget (cents)": result["manual_budget_target_cents"],
                         "sensitivity material": (result["sensitivity"] or {}).get("material")})
planner_table = pd.DataFrame(planner_rows)
display(planner_table)

complete = plan_target(trees_by_class, **dict(PROFILES[0][1]), daily_cost_cents=2500)
print(f"Complete profile formula: {complete['suggested_days']} days x RM 25.00/day = RM {complete['suggested_target_cents'] / 100:.2f} suggested target (operator may accept, edit or ignore)")
low = plan_target(trees_by_class, **dict(PROFILES[3][1]), daily_cost_cents=2500, manual_care_days=30)
print(f"Low-information profile: decision={low['target_decision']} | model target={low['suggested_target_cents']} | manual budgeting 30 days x RM 25.00/day = RM {low['manual_budget_target_cents'] / 100:.2f}")
horizon_conservative = plan_target(trees_by_class, **dict(PROFILES[4][1]), daily_cost_cents=2500, scenario="conservative")
print(f"Horizon-limited conservative scenario: decision={horizon_conservative['target_decision']} | p90 days={horizon_conservative['p90_days']} | reached={horizon_conservative['p90_reached']} | reason={horizon_conservative['abstention_reason']}")

# Retrained compact scorer vs deployed artifact: identical recommendations for the same profiles.
agreements = 0
for _, kwargs in PROFILES:
    a = plan_target(trees_by_class, **kwargs, daily_cost_cents=2500)
    b = plan_target(deployed_trees, **kwargs, daily_cost_cents=2500)
    agreements += int(a["target_decision"] == b["target_decision"] and a["suggested_target_cents"] == b["suggested_target_cents"] and a["p80_days"] == b["p80_days"])
print(f"retrained vs deployed planner decisions agree on {agreements}/{len(PROFILES)} representative profiles")

weekly = compact_probs(trees_by_class, "Dog", 24.0, True, True, "Stray", "Normal")
weeks = np.arange(1, H + 1) * 7
cif_all = np.zeros((H, 5))
alive = 1.0
for k, row in enumerate(weekly):
    if k:
        cif_all[k] = cif_all[k - 1].copy()
    for cause in range(1, 5):
        cif_all[k, cause] += alive * row[cause]
    alive *= row[0]
fig, ax = plt.subplots(figsize=(7.4, 3.2))
ax.plot(weeks, cif_all[:, 1], marker="o", color="#0e4d45", label="Adoption (cumulative incidence)")
ax.plot(weeks, cif_all[:, 1:].sum(axis=1), marker="s", color="#d69e2e", label="Any exit (cumulative incidence)")
ax.set_xlabel("Days from intake (84-day horizon)")
ax.set_ylabel("Probability")
ax.set_ylim(0, 1.02)
ax.set_title("Complete example profile (Dog 24mo, mixed, neutered, stray, normal) - cumulative incidence")
ax.legend(frameon=False, loc="lower right")
plt.tight_layout()
plt.show()
''')

    md('''## 10. What the model does not decide: documented-care rules and the funding engine

Nothing learned in this notebook enters eligibility, priority, ranking, matching or funding. The product's documented-care score is a transparent rules function (category weights + urgency bonus + supporting-document adjustment) with no fitted parameters; sponsor reversion grants use that score plus an organisation-rotation penalty. The cell below shows that permuting any model score leaves the documented-care order unchanged.''')

    code(r'''
WELFARE_BASE = {"emergency_surgery": 0.90, "medical_treatment": 0.78, "rehabilitation": 0.68,
                "vaccination_preventive": 0.52, "nutrition_shelter": 0.45, "shared_facility": 0.42}
URGENCY_BONUS = {"critical": 0.10, "high": 0.06, "medium": 0.02, "routine": 0.0}
needs = pd.DataFrame([
    {"need": "A - emergency surgery", "category": "emergency_surgery", "urgency": "critical", "supporting_doc": True},
    {"need": "B - medical treatment", "category": "medical_treatment", "urgency": "critical", "supporting_doc": True},
    {"need": "C - rehabilitation", "category": "rehabilitation", "urgency": "high", "supporting_doc": True},
    {"need": "D - vaccination preventive", "category": "vaccination_preventive", "urgency": "medium", "supporting_doc": True},
    {"need": "E - shared facility", "category": "shared_facility", "urgency": "high", "supporting_doc": True},
    {"need": "F - nutrition shelter", "category": "nutrition_shelter", "urgency": "routine", "supporting_doc": True},
])
needs["documented_care_score"] = (needs["category"].map(WELFARE_BASE) + needs["urgency"].map(URGENCY_BONUS)
                                  + np.where(needs["supporting_doc"], 0.03, -0.08)).clip(0.15, 0.99).round(4)
base_order = list(needs.sort_values("documented_care_score", ascending=False)["need"])
rng_perm = np.random.default_rng(SEED)
invariant = True
for _ in range(100):
    shuffled = needs.assign(model_score=rng_perm.random(len(needs)))
    order = list(shuffled.sort_values("documented_care_score", ascending=False)["need"])
    invariant = invariant and (order == base_order)
needs["model_score_unused"] = 0.0
print("documented-care order:", base_order)
print("order invariant to random model scores over 100 permutations:", invariant)
assert invariant
display(needs.drop(columns=["model_score_unused"]))
''')

    md('''## 11. Limitations, claims discipline and work not done

- **No Malaysian validation.** All training and external evaluation is US shelter data. The Care Runway Planner is a planning prior, not a Malaysian adoption/care prediction; local recalibration needs a Malaysian partner pilot with local data and consent.
- **External calibration can fail.** Sonoma was reasonable (Brier ≈ 0.12, AUROC ≈ 0.86); **Dallas did not calibrate** (adoption predicted ≈ 4% vs ≈ 40% observed; duration bias ≈ +18 days). That is a documented limitation, not a footnote.
- **Missingness is a shelter fingerprint.** Missingness recovers the training shelter with ≈100% accuracy; the model responds to it; forced missing inputs degrade discrimination. The product mitigates this with low-information abstention, >20% sensitivity screening, manual budgeting and operator override — it does not silently impute.
- **Horizon.** Everything is restricted to an 84-day horizon; durations after day 84 are right-censored. Quantiles not reached in 84 days are reported as not reached, never as an exit at day 84; expected days are horizon-restricted.
- **Exit is not the end of care.** A transfer exit can continue care elsewhere; the model is from intake, not remaining care time for an animal already in care.
- **No measured real-world uplift.** No real donation, adoption or welfare outcome has been measured; we make no causal or Malaysian validation claim.
- **Costs are operator-supplied.** The daily care cost is an input, not a model output; the suggested target is a planning buffer, not a guaranteed fundraising coverage probability.
- **Licensing boundaries.** PetFinder.my competition records, images, identifiers and derivative weights are not redistributed; Sonoma and Dallas raw records are not redistributed; only redistribution-established sources are packaged.
- **What is not reproduced here.** The PetFinder.my exploration counts (unless the competition data is attached), the Phase 0B frozen-holdout donor analysis, the external Sonoma/Dallas evaluations, the temporal-alignment leave-one-shelter-out sensitivity analysis and the reduced common-feature model are **previously computed aggregate evidence**, loaded from public artifacts and labelled as such.
- **Product freeze.** The deployed application is unchanged in this phase; the notebook verifies the model against the shipped artifact and does not call the production API.''')

    md('''## Appendix — reproducibility contract, dataset and execution record

**Dataset snapshot:** `hmarquardt/pawdividend-care-runway-data` version `v1.0.0` (built by `scripts/64_phase6d_build_dataset.py`; 16 files, ~98 MB; every SHA-256 verified in this notebook against the manifest embedded at build time).

| File group | Contents | Licence |
|---|---|---|
| `pawdividend_austin_*` | Austin Animal Center intakes + outcomes CSVs | Public domain |
| `pawdividend_long_beach_*` | City of Long Beach intakes/outcomes CSV | CC BY 4.0 — City of Long Beach Animal Care Services |
| `pawdividend_louisville_*` | Louisville Metro Animal Services CSV | PDDL 1.0 |
| `pawdividend_karlan_list_AER_merged.dta` | Karlan & List (2007) randomised donor experiment | CC0 1.0 |
| `pawdividend_shelter_episodes_three_shelters.parquet` | 249,262 harmonised episodes (Austin, Long Beach, Louisville) | Derived from the above |
| `pawdividend_agg_*.json` | Public aggregate evidence (validation, ablations, historical experiments) | MIT / CC BY 4.0 |
| `pawdividend_model_care_runway_release_v1.json` | Deployed compact model artifact (336 KB) | MIT |

**Excluded from the dataset:** Sonoma and Dallas raw records (licence terms); PetFinder.my competition records, images, identifiers and derivative weights (authorised Kaggle access only); no private GitHub credentials; no production API dependency.

**Reproduce the whole run:** attach the dataset (and optionally the PetFinder competition source), CPU, internet off, **Run all**. Locally: `PAWDIVIDEND_KAGGLE_DATA=$PWD/build/kaggle/pawdividend-care-runway-data-release jupyter nbconvert --to notebook --execute notebooks/pawdividend_competition_notebook.ipynb`. The notebook records its build commit, snapshot version, wall-clock time, peak memory, and reproduced headline metrics in the final cell.

**Consistency with the shipped product:** the retrained compact model is numerically compared with the deployed Phase 6C artifact (Section 8) and the reproduced metrics with the recorded Phase 6B evidence (Section 6); any material discrepancy would have to be explained before publication. The write-up (`reports/phase-5a-final-writeup.md`), model card (`doc/care-runway-model-card.md`), judge README and planned video narration use the same claims.

**Synchronisation:** see `doc/kaggle-sync-and-reproducibility-guide.md` for GitHub↔Kaggle linking, CLI push/status/output commands and the owner-authorised publication checklist. The notebook is kept private during verification.

''')

    code(r'''
from datetime import datetime, timezone
import resource

NOTEBOOK_BUILD_COMMIT = "__NOTEBOOK_COMMIT__"
elapsed = time.time() - EXEC_STARTED
peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
peak_mb = peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024
print("Notebook build commit:", NOTEBOOK_BUILD_COMMIT)
print("Snapshot version:", "v1.0.0")
print("Executed (UTC):", datetime.now(timezone.utc).isoformat())
print("Notebook wall-clock seconds:", round(elapsed, 1))
print("Peak process RSS (MB):", round(peak_mb, 1))
print("Reproduced headline metrics (release model, internal macro):")
print("  adoption Brier 84d =", macro_table.loc[0, "adoption Brier 84d"],
      "| adoption AUROC 84d =", macro_table.loc[0, "adoption AUROC 84d"],
      "| duration MAE (days) =", macro_table.loc[0, "duration MAE (days)"])
print("Max absolute discrepancy vs recorded Phase 6B metrics:", round(max_discrepancy, 6))
print("Pure-Python vs LightGBM max abs probability difference:", round(max_lightgbm_diff, 10))
print("Retrained compact model vs deployed artifact max abs probability difference:", round(max_deployed_diff, 10))
''')

    # ---- assembly ------------------------------------------------------------
    for cell in CELLS:
        source = "".join(cell["source"])
        if "SEED = 42" in source and "import lightgbm" in source:
            source = source.replace("SEED = 42", "SEED = 42\nEXEC_STARTED = time.time()", 1)
        if "__EXPECTED_SHA256__" in source:
            source = source.replace("__EXPECTED_SHA256__", expected_json)
        if "__NOTEBOOK_COMMIT__" in source:
            source = source.replace("__NOTEBOOK_COMMIT__", commit)
        source = source.replace("v1.0.0", manifest["snapshot_version"])
        source = source.replace("16 files, ~98 MB", f"16 files, ~{manifest['total_bytes'] / 1e6:.0f} MB")
        source = source.replace("hmarquardt/pawdividend-care-runway-data", manifest["kaggle_dataset_id"])
        if cell["cell_type"] == "code":
            compile(source, "<notebook-cell>", "exec")
        cell["source"] = source.splitlines(keepends=True)

    notebook = {
        "cells": CELLS,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    kernel_stage.mkdir(parents=True, exist_ok=True)
    staged_notebook = kernel_stage / OUT.name
    staged_notebook.write_text(OUT.read_text(encoding="utf-8"), encoding="utf-8")
    kernel_metadata = {
        "id": f"{args.kaggle_username}/{args.kernel_slug}",
        "title": args.kernel_title,
        "code_file": OUT.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": not args.public,
        "enable_gpu": False,
        "enable_internet": False,
        "dataset_sources": [manifest["kaggle_dataset_id"]],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    (kernel_stage / "kernel-metadata.json").write_text(json.dumps(kernel_metadata, indent=2) + "\n", encoding="utf-8")

    build_record = {
        "phase": "6D",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "notebook": "notebooks/pawdividend_competition_notebook.ipynb",
        "notebook_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),
        "build_commit": commit,
        "snapshot_version": manifest["snapshot_version"],
        "kaggle_dataset_id": manifest["kaggle_dataset_id"],
        "expected_snapshot_files_verified_in_notebook": len(expected),
        "cells": len(CELLS),
        "code_cells": sum(1 for c in CELLS if c["cell_type"] == "code"),
        "markdown_cells": sum(1 for c in CELLS if c["cell_type"] == "markdown"),
        "kernel_staging_directory": (str(kernel_stage.relative_to(ROOT)) if kernel_stage.is_relative_to(ROOT) else str(kernel_stage)) + " (gitignored)",
        "kernel_metadata": kernel_metadata,
        "figures_expected": 8,
        "notes": [
            "Notebook is generated from scripts/63_build_phase6d_notebook.py and must be executed cleanly before Kaggle publication.",
            "The embedded EXPECTED_SHA256 map fails closed on any dataset checksum mismatch.",
            "PetFinder competition data is optional; restricted records are never redistributed.",
            "Sonoma/Dallas raw records are not redistributed; external evidence is previously computed aggregate evidence.",
        ],
    }
    build_record_path = ROOT / "artifacts" / "public" / "phase6d_notebook_build.json"
    build_record_path.write_text(json.dumps(build_record, indent=2) + "\n", encoding="utf-8")
    print("notebook ->", OUT, "| cells:", len(CELLS), "| sha256:", build_record["notebook_sha256"][:16] + "...")
    print("kernel staging ->", kernel_stage)
    print("build record ->", build_record_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
