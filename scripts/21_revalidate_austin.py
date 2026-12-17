"""Run the frozen Phase 2B Austin evaluation without modifying original artifacts."""

from __future__ import annotations

import hashlib
import time
from collections import Counter

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from aifurgood.austin_validation import _map_competing_outcome, _parse_age_months
from aifurgood.config import ARTIFACTS_PUBLIC_DIR, EXTERNAL_DATA_DIR, GLOBAL_SEED, PROJECT_ROOT
from aifurgood.governance import get_process_peak_rss_mb, save_json, sha256_file

HORIZON = pd.Timedelta(days=30)
CAL_START = pd.Timestamp("2020-01-01", tz="UTC")
FINAL_START = pd.Timestamp("2021-01-01", tz="UTC")
ARCHIVAL_START = pd.Timestamp("2023-01-01", tz="UTC")


def episodes(intakes, outcomes):
    intakes = intakes.drop_duplicates().copy()
    outcomes = outcomes.drop_duplicates().copy()
    for frame in (intakes, outcomes):
        frame["event_time"] = pd.to_datetime(frame["datetime"], errors="coerce", format="mixed", utc=True)
    intakes = intakes.dropna(subset=["event_time", "animal_id"])
    outcomes = outcomes.dropna(subset=["event_time", "animal_id"])
    intakes = intakes[intakes["event_time"] < ARCHIVAL_START]
    outcomes = outcomes[outcomes["event_time"] < ARCHIVAL_START]
    windows = intakes.groupby(["animal_id", "event_time"], sort=False).size().rename("intake_count").reset_index()
    windows = windows.sort_values("event_time")
    windows["next_intake"] = windows.groupby("animal_id")["event_time"].shift(-1)
    assigned = pd.merge_asof(
        outcomes.sort_values("event_time"), windows[["animal_id", "event_time"]].rename(
            columns={"event_time": "intake_time"},
        ), left_on="event_time", right_on="intake_time", by="animal_id",
    ).dropna(subset=["intake_time"])
    # Adjudicate ambiguity using only exits visible by the decision horizon.
    assigned = assigned[assigned["event_time"] <= assigned["intake_time"] + HORIZON].copy()
    assigned["event"] = assigned["outcome_type"].map(
        lambda value: _map_competing_outcome(value) if pd.notna(value) and str(value).strip() else "Unknown",
    )
    # Multiple same-kind records at the same time have one interpretation.
    assigned = assigned.drop_duplicates(["animal_id", "intake_time", "event_time", "event"])
    exit_summary = assigned.groupby(["animal_id", "intake_time"]).agg(
        exit_time=("event_time", "min"), event=("event", "first"), exit_count=("event", "size"),
    ).reset_index()
    cohort = intakes.drop_duplicates(["animal_id", "event_time"]).merge(
        windows, on=["animal_id", "event_time"], validate="one_to_one",
    ).merge(
        exit_summary.rename(columns={"intake_time": "event_time"}),
        on=["animal_id", "event_time"], how="left", validate="one_to_one",
    )
    cutoff = ARCHIVAL_START
    cohort["deadline"] = cohort["event_time"] + HORIZON
    early_exit = cohort["exit_time"] <= cohort["deadline"]
    early_reintake = cohort["next_intake"] <= cohort["deadline"]
    ambiguous = ((cohort["intake_count"] != 1) | (cohort["exit_count"] > 1)
                 | (cohort["exit_time"] == cohort["event_time"]))
    unknown = ambiguous | (early_exit & cohort["event"].eq("Unknown")) | (~early_exit & early_reintake)
    known = ~unknown & (cohort["deadline"] <= cutoff)
    cohort["known"] = known
    cohort["label"] = (~(early_exit & cohort["event"].eq("Adoption"))).astype(int)
    cohort["episode_outcome"] = np.where(known, np.where(early_exit, cohort["event"], "No_exit_by_30d"), "Unknown")
    return cohort


def features(frame):
    age = frame["age_upon_intake"].map(_parse_age_months)
    log_age = np.log1p(age.clip(upper=240).fillna(0))
    cat = frame["animal_type"].eq("Cat").astype(int)
    return pd.DataFrame({
        "cat": cat, "log_age": log_age, "log_age_sq": log_age**2,
        "cat_log_age": cat * log_age, "age_missing": age.isna().astype(int),
        "mixed": frame["breed"].str.contains("Mix|/", case=False, na=False).astype(int),
        "breed_missing": frame["breed"].isna().astype(int),
        "stray": frame["intake_type"].eq("Stray").astype(int),
        "intake_type_missing": frame["intake_type"].isna().astype(int),
    })


def metrics(frame, scores):
    y = frame["label"].to_numpy()
    scores = np.asarray(scores)
    groups = pd.Series(np.arange(len(frame))).groupby(frame["animal_id"].to_numpy(), sort=False).agg(list)
    groups = [np.asarray(group, dtype=int) for group in groups]
    rng = np.random.default_rng(GLOBAL_SEED)
    draws = []
    for _ in range(200):
        indices = np.concatenate([groups[i] for i in rng.integers(len(groups), size=len(groups))])
        draws.append((roc_auc_score(y[indices], scores[indices]), brier_score_loss(y[indices], scores[indices])))
    bins = pd.DataFrame({"actual": y, "prediction": scores}).groupby(
        np.minimum(9, np.floor(scores * 10)), observed=True,
    ).agg(n=("actual", "size"), observed=("actual", "mean"), prediction=("prediction", "mean")).round(5)
    return {
        "auroc": roc_auc_score(y, scores), "average_precision": average_precision_score(y, scores),
        "brier": brier_score_loss(y, scores),
        "auroc_cluster_ci95": np.percentile(draws, [2.5, 97.5], axis=0)[:, 0].tolist(),
        "brier_cluster_ci95": np.percentile(draws, [2.5, 97.5], axis=0)[:, 1].tolist(),
        "reliability": bins.reset_index(drop=True).to_dict("records"),
    }


def fingerprint(frame):
    hashed = hashlib.sha256()
    for row in frame.sort_values(["animal_id", "event_time"]).itertuples():
        hashed.update(f"{row.animal_id}\t{row.event_time.isoformat()}\t{int(row.known)}\n".encode())
    return hashed.hexdigest()


def main():
    started = time.perf_counter()
    source = EXTERNAL_DATA_DIR / "austin_animal_center"
    intake_file, outcome_file = (source / f"aac_{part}_2013_2025.csv" for part in ("intakes", "outcomes"))
    intakes, outcomes = (pd.read_csv(p, low_memory=False) for p in (intake_file, outcome_file))
    frame = episodes(intakes, outcomes)
    prior = set(frame.loc[frame["event_time"] < FINAL_START, "animal_id"])
    frame = frame[frame["animal_type"].isin(["Cat", "Dog"])]
    fit = frame[frame["known"] & (frame["deadline"] < CAL_START)]
    calibrate = frame[frame["known"] & (frame["event_time"] >= CAL_START) & (frame["deadline"] < FINAL_START)]
    forward = frame[(frame["event_time"] >= FINAL_START) & (frame["deadline"] < ARCHIVAL_START)]
    unseen = forward[~forward["animal_id"].isin(prior)]
    assert not set(unseen["animal_id"]).intersection(set(fit["animal_id"]) | set(calibrate["animal_id"]))
    protocol = PROJECT_ROOT / "research/phase-2b-austin-protocol.md"
    freeze = {
        "protocol_sha256": sha256_file(protocol), "source_sha256": {
            "intakes": sha256_file(intake_file), "outcomes": sha256_file(outcome_file),
        },
        "cohort_sha256": {"temporal": fingerprint(forward), "unseen": fingerprint(unseen)},
        "records": {"fit": len(fit), "calibration": len(calibrate), "temporal": len(forward), "unseen": len(unseen)},
    }
    frozen_path = ARTIFACTS_PUBLIC_DIR / "phase2b_austin_cohort_freeze_v2.json"
    if frozen_path.exists():
        import json
        if json.loads(frozen_path.read_text()) != freeze:
            raise RuntimeError("The Phase 2B Austin frozen cohort changed.")
    else:
        save_json(frozen_path, freeze)

    x_fit, x_cal = features(fit), features(calibrate)
    scale = StandardScaler().fit(x_fit)
    lr = LogisticRegression(C=0.5, max_iter=300, random_state=GLOBAL_SEED).fit(scale.transform(x_fit), fit["label"])
    tree = LGBMClassifier(
        n_estimators=60, num_leaves=9, learning_rate=0.06, min_child_samples=150,
        random_state=GLOBAL_SEED, n_jobs=2, verbosity=-1, deterministic=True, force_col_wise=True,
    ).fit(x_fit, fit["label"])

    def calibration(raw):
        return LogisticRegression(C=100, random_state=GLOBAL_SEED).fit(raw.reshape(-1, 1), calibrate["label"])

    lr_cal = calibration(lr.decision_function(scale.transform(x_cal)))
    tree_cal = calibration(tree.predict(x_cal, raw_score=True))
    result = {"evidence": "derived", "protocol_revision": 2, "seed": GLOBAL_SEED, "freeze": freeze, "tracks": {}}
    for name, population in (("temporal", forward), ("unseen", unseen)):
        scored = population[population["known"]]
        x = features(scored)
        model_scores = {
            "training_prevalence": np.full(len(x), fit["label"].mean()),
            "fixed_age_species_score": np.clip(
                0.43 + 0.065 * x["log_age"] - 0.03 * x["cat"] + 0.1 * x["age_missing"], 0.05, 0.95,
            ),
            "logistic_platt": lr_cal.predict_proba(lr.decision_function(scale.transform(x)).reshape(-1, 1))[:, 1],
            "lightgbm_platt": tree_cal.predict_proba(tree.predict(x, raw_score=True).reshape(-1, 1))[:, 1],
        }
        unknown = len(population) - len(scored)
        positive = int(scored["label"].sum())
        result["tracks"][name] = {
            "episodes": len(population), "scored_episodes": len(scored),
            "animals": int(population["animal_id"].nunique()),
            "episodes_with_prior_animal": int(population["animal_id"].isin(prior).sum()),
            "unknown_label_episodes": unknown,
            "positive_fraction_bounds_including_unknown": [positive / len(population), (positive + unknown) / len(population)],
            "observed_outcomes": dict(Counter(population["episode_outcome"])),
            "models": {model: metrics(scored, scores) for model, scores in model_scores.items()},
        }
    result["wall_seconds"] = time.perf_counter() - started
    result["peak_rss_mb"] = get_process_peak_rss_mb()
    save_json(ARTIFACTS_PUBLIC_DIR / "phase2b_austin_revalidation_v2.json", result)


if __name__ == "__main__":
    main()
