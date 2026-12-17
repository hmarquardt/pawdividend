"""Aggregate exploratory data analysis and leakage-safe CV splitting for PetFinder Adoption Prediction."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats
from sklearn.model_selection import StratifiedGroupKFold

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    GLOBAL_SEED,
)
from aifurgood.governance import save_json, sha256_file, utc_now_iso

PRE_OUTCOME_FEATURE_AUDIT: dict[str, dict[str, str]] = {
    "Type": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Species (1=Dog, 2=Cat); fixed at intake/listing.",
    },
    "Name": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "Listing name; may be blank or annotated during listing lifecycle.",
    },
    "Age": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "Age in months at listing snapshot; 0 months and extreme values require cleaning.",
    },
    "Breed1": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Primary breed taxonomy ID; visual rescuer estimate for mixed animals.",
    },
    "Breed2": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Secondary breed ID (0 indicates none/not specified).",
    },
    "Gender": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "1=Male, 2=Female, 3=Mixed (multi-pet listings).",
    },
    "Color1": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Primary coat color ID.",
    },
    "Color2": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Secondary coat color ID (0=none).",
    },
    "Color3": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Tertiary coat color ID (0=none).",
    },
    "MaturitySize": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Expected adult size (1=Small, 2=Medium, 3=Large, 4=Extra Large, 0=Not Specified).",
    },
    "FurLength": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "1=Short, 2=Medium, 3=Long, 0=Not Specified.",
    },
    "Vaccinated": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "1=Yes, 2=No, 3=Not Sure; medical status may update while listed.",
    },
    "Dewormed": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "1=Yes, 2=No, 3=Not Sure; medical status may update while listed.",
    },
    "Sterilized": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "1=Yes, 2=No, 3=Not Sure; may reflect longer-stay sterilization during shelter stay.",
    },
    "Health": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "1=Healthy, 2=Minor Injury, 3=Serious Injury, 0=Not Specified.",
    },
    "Quantity": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Number of pets in listing (>1 indicates litter/group).",
    },
    "Fee": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "Adoption fee in MYR (0=Free); rescuers may waive or discount fees over time.",
    },
    "State": {
        "category": "pre_outcome_static",
        "available_before_outcome": "yes",
        "notes": "Malaysian state/territory location ID.",
    },
    "RescuerID": {
        "category": "outcome_or_id",
        "available_before_outcome": "grouping_only",
        "notes": "Identifier for rescuer/shelter; high target clustering—MUST be used for GroupCV, NOT as a raw model ID feature.",
    },
    "VideoAmt": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "Count of videos at listing snapshot; could increase with listing age.",
    },
    "Description": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "Listing text; may occasionally contain post-listing edits (e.g., adopted updates).",
    },
    "PetID": {
        "category": "outcome_or_id",
        "available_before_outcome": "no_identifier",
        "notes": "Unique listing identifier; exclude from features.",
    },
    "PhotoAmt": {
        "category": "listing_snapshot_mutable",
        "available_before_outcome": "yes_with_caution",
        "notes": "Declared photo count at snapshot; could reflect edits while listed.",
    },
    "AdoptionSpeed": {
        "category": "outcome_or_id",
        "available_before_outcome": "no_target",
        "notes": "Target: ordinal/interval-censored adoption speed window (0..4).",
    },
}


def get_safe_pre_outcome_features(include_mutable_snapshot: bool = True) -> list[str]:
    """Return column names permissible as predictive features (excluding IDs and target)."""
    allowed = {"pre_outcome_static"}
    if include_mutable_snapshot:
        allowed.add("listing_snapshot_mutable")
    return [
        col
        for col, info in PRE_OUTCOME_FEATURE_AUDIT.items()
        if info["category"] in allowed
    ]


def make_adoption_cv_splits(
    df: pd.DataFrame, n_splits: int = 5, seed: int = GLOBAL_SEED
) -> np.ndarray:
    """Create deterministic StratifiedGroupKFold assignments grouped by RescuerID."""
    cv = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    folds = np.full(len(df), -1, dtype=np.int64)
    y = df["AdoptionSpeed"].to_numpy()
    groups = df["RescuerID"].astype(str).to_numpy()
    for fold_idx, (_, val_idx) in enumerate(cv.split(df, y, groups)):
        folds[val_idx] = fold_idx
    return folds


def _gini(values: np.ndarray) -> float:
    arr = np.sort(np.asarray(values, dtype=np.float64))
    if len(arr) == 0 or np.sum(arr) == 0:
        return 0.0
    n = len(arr)
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * arr) / (n * np.sum(arr))) - (n + 1) / n)


def _cramers_v(x: pd.Series, y: pd.Series) -> float:
    table = pd.crosstab(x, y)
    if table.shape[0] < 2 or table.shape[1] < 2:
        return 0.0
    chi2, _, _, _ = stats.chi2_contingency(table)
    n = table.to_numpy().sum()
    min_dim = min(table.shape) - 1
    if n == 0 or min_dim <= 0:
        return 0.0
    return float(np.sqrt(chi2 / (n * min_dim)))


def _target_breakdown_by_category(
    df: pd.DataFrame,
    col: str,
    label_map: dict[Any, str] | None = None,
    top_n: int | None = None,
) -> dict[str, Any]:
    vc = df[col].value_counts(dropna=False)
    if top_n is not None:
        cats = vc.index[:top_n].tolist()
        sub = df[df[col].isin(cats)]
    else:
        cats = vc.index.tolist()
        sub = df

    rows = []
    for cat in cats:
        grp = sub[sub[col] == cat]
        n = int(len(grp))
        speed_counts = grp["AdoptionSpeed"].value_counts().to_dict()
        label = label_map.get(cat, str(cat)) if label_map else str(cat)
        rows.append(
            {
                "code": int(cat) if isinstance(cat, (int, np.integer)) else str(cat),
                "label": label,
                "count": n,
                "pct_of_total": round(100.0 * n / len(df), 3),
                "mean_adoption_speed": round(float(grp["AdoptionSpeed"].mean()), 4),
                "pct_speed_0_to_2": round(
                    100.0 * float((grp["AdoptionSpeed"] <= 2).mean()), 3
                ),
                "pct_speed_4_slow_or_unadopted": round(
                    100.0 * float((grp["AdoptionSpeed"] == 4).mean()), 3
                ),
                "speed_counts": {str(k): int(speed_counts.get(k, 0)) for k in range(5)},
            }
        )
    return {
        "cramers_v_with_target": round(_cramers_v(df[col], df["AdoptionSpeed"]), 4),
        "categories": rows,
    }


def _parse_sentiment_worker(path_str: str) -> dict[str, Any]:
    p = Path(path_str)
    pet_id = p.stem
    try:
        with p.open("r", encoding="utf-8") as f:
            obj = json.load(f)
        doc = obj.get("documentSentiment", {})
        sentences = obj.get("sentences", [])
        entities = obj.get("entities", [])
        return {
            "pet_id": pet_id,
            "ok": True,
            "score": float(doc.get("score")) if doc.get("score") is not None else None,
            "magnitude": float(doc.get("magnitude"))
            if doc.get("magnitude") is not None
            else None,
            "sentence_count": len(sentences) if isinstance(sentences, list) else 0,
            "entity_count": len(entities) if isinstance(entities, list) else 0,
            "language": obj.get("language"),
        }
    except Exception:
        return {"pet_id": pet_id, "ok": False}


def _parse_metadata_worker(path_str: str) -> dict[str, Any]:
    p = Path(path_str)
    stem = p.stem
    pet_id = stem.rsplit("-", 1)[0] if "-" in stem else stem
    is_primary = stem.endswith("-1")
    try:
        with p.open("r", encoding="utf-8") as f:
            obj = json.load(f)
        labels = obj.get("labelAnnotations", [])
        faces = obj.get("faceAnnotations", [])
        crops = obj.get("cropHintsAnnotation", {}).get("cropHints", [])
        text_ann = obj.get("textAnnotations", [])
        top_score = (
            float(labels[0].get("score"))
            if isinstance(labels, list) and labels and "score" in labels[0]
            else None
        )
        return {
            "pet_id": pet_id,
            "is_primary": is_primary,
            "ok": True,
            "label_count": len(labels) if isinstance(labels, list) else 0,
            "top_label_score": top_score,
            "has_face_annotation": bool(faces),
            "has_crop_hint": bool(crops),
            "has_text_annotation": bool(text_ann),
        }
    except Exception:
        return {"pet_id": pet_id, "is_primary": is_primary, "ok": False}


def _primary_image_stats_worker(path_str: str) -> dict[str, Any]:
    p = Path(path_str)
    stem = p.stem
    pet_id = stem.rsplit("-", 1)[0] if "-" in stem else stem
    try:
        sha = sha256_file(p)
        sz = p.stat().st_size
        with Image.open(p) as img:
            w, h = img.size
        return {
            "pet_id": pet_id,
            "is_primary": stem.endswith("-1"),
            "ok": True,
            "sha256": sha,
            "size_bytes": sz,
            "width": int(w),
            "height": int(h),
            "aspect_ratio": float(w / h) if h else None,
        }
    except Exception:
        return {"pet_id": pet_id, "is_primary": stem.endswith("-1"), "ok": False}


def _numeric_quantiles(arr: pd.Series | np.ndarray) -> dict[str, float]:
    s = pd.Series(arr).dropna().astype(float)
    if len(s) == 0:
        return {}
    return {
        "count": int(len(s)),
        "mean": round(float(s.mean()), 4),
        "std": round(float(s.std(ddof=1)), 4) if len(s) > 1 else 0.0,
        "min": round(float(s.min()), 4),
        "p05": round(float(np.percentile(s, 5)), 4),
        "p25": round(float(np.percentile(s, 25)), 4),
        "median": round(float(np.percentile(s, 50)), 4),
        "p75": round(float(np.percentile(s, 75)), 4),
        "p95": round(float(np.percentile(s, 95)), 4),
        "p99": round(float(np.percentile(s, 99)), 4),
        "max": round(float(s.max()), 4),
    }


def _rescuer_clustering_analysis(
    train_df: pd.DataFrame, test_df: pd.DataFrame
) -> tuple[dict[str, Any], dict[str, Any]]:
    tr_counts = train_df["RescuerID"].astype(str).value_counts()
    te_counts = test_df["RescuerID"].astype(str).value_counts()
    tr_set = set(tr_counts.index)
    te_set = set(te_counts.index)
    overlap = tr_set & te_set

    # Share of listings held by top rescuers
    tr_sorted = tr_counts.to_numpy()
    n_tr_rescuers = len(tr_sorted)
    total_tr = len(train_df)

    def _top_share(frac: float) -> float:
        k = max(1, int(np.ceil(frac * n_tr_rescuers)))
        return round(100.0 * float(tr_sorted[:k].sum()) / total_tr, 3)

    # ANOVA R^2 and ICC(1) on rescuers with >=2 and >=5 listings
    def _icc_stats(min_size: int) -> dict[str, Any]:
        eligible_ids = tr_counts[tr_counts >= min_size].index
        sub = train_df[train_df["RescuerID"].isin(eligible_ids)]
        k_groups = len(eligible_ids)
        n_obs = len(sub)
        if k_groups < 2 or n_obs <= k_groups:
            return {"eligible_rescuers": k_groups, "eligible_listings": n_obs}
        grand_mean = sub["AdoptionSpeed"].mean()
        grp = sub.groupby("RescuerID")["AdoptionSpeed"]
        sizes = grp.size().to_numpy(dtype=np.float64)
        means = grp.mean().to_numpy(dtype=np.float64)
        ss_between = float(np.sum(sizes * (means - grand_mean) ** 2))
        ss_total = float(np.sum((sub["AdoptionSpeed"].to_numpy() - grand_mean) ** 2))
        ss_within = ss_total - ss_between
        ms_between = ss_between / (k_groups - 1)
        ms_within = ss_within / (n_obs - k_groups)
        k0 = (n_obs - np.sum(sizes**2) / n_obs) / (k_groups - 1)
        icc1 = (ms_between - ms_within) / (ms_between + (k0 - 1.0) * ms_within)
        return {
            "eligible_rescuers": int(k_groups),
            "eligible_listings": int(n_obs),
            "anova_r2": round(ss_between / ss_total, 4) if ss_total > 0 else 0.0,
            "icc1": round(float(icc1), 4),
            "mean_group_size": round(float(sizes.mean()), 2),
        }

    # Exact description hash overlap across different rescuers
    tr_desc = train_df["Description"].fillna("").astype(str).str.strip().str.lower()
    te_desc = test_df["Description"].fillna("").astype(str).str.strip().str.lower()
    tr_valid = train_df[tr_desc != ""].copy()
    tr_valid["desc_hash"] = tr_desc[tr_desc != ""].apply(
        lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
    )
    te_valid = test_df[te_desc != ""].copy()
    te_valid["desc_hash"] = te_desc[te_desc != ""].apply(
        lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
    )
    cross_rescuer_desc = int(
        (tr_valid.groupby("desc_hash")["RescuerID"].nunique() > 1).sum()
    )
    train_test_desc_overlap = len(set(tr_valid["desc_hash"]) & set(te_valid["desc_hash"]))

    summary = {
        "train_unique_rescuers": int(n_tr_rescuers),
        "test_unique_rescuers": int(len(te_counts)),
        "train_test_rescuer_overlap": int(len(overlap)),
        "train_listings_per_rescuer_quantiles": _numeric_quantiles(tr_sorted),
        "test_listings_per_rescuer_quantiles": _numeric_quantiles(te_counts.to_numpy()),
        "train_single_listing_rescuers": int((tr_counts == 1).sum()),
        "train_pct_single_listing_rescuers": round(
            100.0 * float((tr_counts == 1).mean()), 3
        ),
        "train_top_1pct_rescuers_listing_share_pct": _top_share(0.01),
        "train_top_5pct_rescuers_listing_share_pct": _top_share(0.05),
        "train_top_10pct_rescuers_listing_share_pct": _top_share(0.10),
        "train_max_listings_single_rescuer": int(tr_sorted[0]),
        "train_gini_concentration": round(_gini(tr_sorted), 4),
        "target_homogeneity_min2": _icc_stats(2),
        "target_homogeneity_min5": _icc_stats(5),
        "distinct_descriptions_shared_across_multiple_train_rescuers": cross_rescuer_desc,
        "distinct_descriptions_shared_train_vs_test": train_test_desc_overlap,
    }
    private = {
        "top_10_train_rescuer_counts_anonymized": [int(x) for x in tr_sorted[:10]],
        "train_test_overlapping_rescuer_count": len(overlap),
    }
    return summary, private


def run_eda_adoption(max_workers: int = 6) -> dict[str, Any]:
    """Run aggregate EDA on PetFinder Adoption Prediction and verify grouped CV splits."""
    train_df = pd.read_csv(ADOPTION_DIR / "train" / "train.csv")
    test_df = pd.read_csv(ADOPTION_DIR / "test" / "test.csv")
    breeds_df = pd.read_csv(ADOPTION_DIR / "breed_labels.csv")
    colors_df = pd.read_csv(ADOPTION_DIR / "color_labels.csv")
    states_df = pd.read_csv(ADOPTION_DIR / "state_labels.csv")

    breed_map = dict(zip(breeds_df["BreedID"], breeds_df["BreedName"]))
    breed_map[0] = "None / Unspecified"
    color_map = dict(zip(colors_df["ColorID"], colors_df["ColorName"]))
    color_map[0] = "None / Unspecified"
    state_map = dict(zip(states_df["StateID"], states_df["StateName"]))

    # Target distribution
    target_counts = train_df["AdoptionSpeed"].value_counts().sort_index()
    n_train = len(train_df)
    cum = 0
    target_dist = []
    window_labels = {
        0: "Same day (0 days)",
        1: "1-7 days",
        2: "8-30 days",
        3: "31-90 days",
        4: "No adoption after 100 days (right-censored)",
    }
    for k in range(5):
        c = int(target_counts.get(k, 0))
        cum += c
        target_dist.append(
            {
                "class": k,
                "window_definition": window_labels[k],
                "count": c,
                "pct": round(100.0 * c / n_train, 3),
                "cumulative_pct": round(100.0 * cum / n_train, 3),
            }
        )

    # Derived categorical indicators for analysis
    work = train_df.copy()
    work["is_mixed_breed"] = np.where(
        (work["Breed1"] == 307) | (work["Breed2"] != 0), "Mixed/Multi-Breed", "Single Named Breed"
    )
    work["age_bucket"] = pd.cut(
        work["Age"],
        bins=[-1, 0, 3, 12, 36, 84, 10000],
        labels=["0m", "1-3m", "4-12m", "13-36m", "37-84m", ">84m"],
    ).astype(str)
    work["fee_bucket"] = pd.cut(
        work["Fee"],
        bins=[-1, 0, 50, 150, 300, 100000],
        labels=["Free (0)", "1-50 MYR", "51-150 MYR", "151-300 MYR", ">300 MYR"],
    ).astype(str)
    work["photo_bucket"] = pd.cut(
        work["PhotoAmt"],
        bins=[-1, 0, 1, 3, 6, 1000],
        labels=["0 photos", "1 photo", "2-3 photos", "4-6 photos", "7+ photos"],
    ).astype(str)
    work["quantity_bucket"] = np.where(work["Quantity"] == 1, "Single (1)", "Group (>1)")

    desc_series = work["Description"].fillna("").astype(str)
    work["has_description"] = np.where(desc_series.str.strip() != "", "Has Description", "Missing/Empty")
    work["desc_char_len"] = desc_series.str.len()
    work["desc_word_len"] = desc_series.str.split().str.len()

    # Missingness (explicit NaN + implicit sentinel codes) train vs test
    def _missing_summary(df: pd.DataFrame) -> dict[str, Any]:
        return {
            "row_count": int(len(df)),
            "explicit_null_pct": {
                col: round(100.0 * float(df[col].isna().mean()), 3) for col in df.columns
            },
            "implicit_missing_or_unspecified_pct": {
                "Name_blank_or_null": round(
                    100.0 * float((df["Name"].fillna("").astype(str).str.strip() == "").mean()), 3
                ),
                "Description_blank_or_null": round(
                    100.0
                    * float((df["Description"].fillna("").astype(str).str.strip() == "").mean()),
                    3,
                ),
                "Age_eq_0": round(100.0 * float((df["Age"] == 0).mean()), 3),
                "Breed1_eq_0": round(100.0 * float((df["Breed1"] == 0).mean()), 3),
                "Breed2_eq_0": round(100.0 * float((df["Breed2"] == 0).mean()), 3),
                "Color2_eq_0": round(100.0 * float((df["Color2"] == 0).mean()), 3),
                "Color3_eq_0": round(100.0 * float((df["Color3"] == 0).mean()), 3),
                "MaturitySize_eq_0": round(100.0 * float((df["MaturitySize"] == 0).mean()), 3),
                "FurLength_eq_0": round(100.0 * float((df["FurLength"] == 0).mean()), 3),
                "Health_eq_0": round(100.0 * float((df["Health"] == 0).mean()), 3),
                "Vaccinated_not_sure_3": round(100.0 * float((df["Vaccinated"] == 3).mean()), 3),
                "Dewormed_not_sure_3": round(100.0 * float((df["Dewormed"] == 3).mean()), 3),
                "Sterilized_not_sure_3": round(100.0 * float((df["Sterilized"] == 3).mean()), 3),
                "PhotoAmt_eq_0": round(100.0 * float((df["PhotoAmt"] == 0).mean()), 3),
            },
        }

    # Sentiment JSON stats for train
    sent_files = sorted(str(p) for p in (ADOPTION_DIR / "train_sentiment").glob("*.json"))
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        sent_rows = list(pool.map(_parse_sentiment_worker, sent_files, chunksize=128))
    sent_df = pd.DataFrame([r for r in sent_rows if r.get("ok")])
    sent_merged = work[["PetID", "AdoptionSpeed"]].merge(
        sent_df, left_on="PetID", right_on="pet_id", how="left"
    )
    sent_valid = sent_merged.dropna(subset=["score", "magnitude"])
    sent_corr_score = stats.spearmanr(sent_valid["score"], sent_valid["AdoptionSpeed"])
    sent_corr_mag = stats.spearmanr(sent_valid["magnitude"], sent_valid["AdoptionSpeed"])

    # Metadata JSON stats for train
    meta_files = sorted(str(p) for p in (ADOPTION_DIR / "train_metadata").glob("*.json"))
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        meta_rows = list(pool.map(_parse_metadata_worker, meta_files, chunksize=256))
    meta_df = pd.DataFrame([r for r in meta_rows if r.get("ok")])
    meta_primary = meta_df[meta_df["is_primary"]]

    # Image stats (all train images + primary -1.jpg)
    img_files = sorted(str(p) for p in (ADOPTION_DIR / "train_images").glob("*.jpg"))
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        img_rows = list(pool.map(_primary_image_stats_worker, img_files, chunksize=256))
    img_df = pd.DataFrame([r for r in img_rows if r.get("ok")])
    primary_imgs = img_df[img_df["is_primary"]]

    # Correlations of numeric features with AdoptionSpeed
    numeric_corr = {}
    for col in ["Age", "Fee", "Quantity", "PhotoAmt", "VideoAmt", "desc_char_len", "desc_word_len"]:
        rho, pval = stats.spearmanr(work[col], work["AdoptionSpeed"])
        numeric_corr[col] = {
            "spearman_rho": round(float(rho), 4),
            "p_value": float(pval),
            "quantiles": _numeric_quantiles(work[col]),
        }

    # Rescuer clustering + image duplicate across rescuers
    rescuer_summary, rescuer_priv = _rescuer_clustering_analysis(train_df, test_df)
    img_with_rescuer = img_df.merge(
        train_df[["PetID", "RescuerID"]].astype(str),
        left_on="pet_id",
        right_on="PetID",
        how="left",
    )
    img_sha_rescuers = img_with_rescuer.groupby("sha256")["RescuerID"].nunique()
    img_sha_pets = img_with_rescuer.groupby("sha256")["pet_id"].nunique()
    rescuer_summary["exact_image_sha256_shared_across_pets_in_train"] = int(
        (img_sha_pets > 1).sum()
    )
    rescuer_summary["exact_image_sha256_shared_across_rescuers_in_train"] = int(
        (img_sha_rescuers > 1).sum()
    )

    # CV split verification
    folds = make_adoption_cv_splits(train_df, n_splits=5, seed=GLOBAL_SEED)
    cv_report = []
    fold_rescuer_sets = []
    for f_idx in range(5):
        mask = folds == f_idx
        sub = train_df[mask]
        rset = set(sub["RescuerID"].astype(str))
        fold_rescuer_sets.append(rset)
        vc = sub["AdoptionSpeed"].value_counts(normalize=True).to_dict()
        cv_report.append(
            {
                "fold": f_idx,
                "row_count": int(mask.sum()),
                "unique_rescuers": len(rset),
                "class_proportions": {str(k): round(float(vc.get(k, 0.0)), 4) for k in range(5)},
            }
        )
    max_fold_rescuer_overlap = max(
        len(fold_rescuer_sets[i] & fold_rescuer_sets[j])
        for i in range(5)
        for j in range(i + 1, 5)
    )

    # Train vs Test shift check on key attributes
    train_test_shift = {
        "species_dog_pct": {
            "train": round(100.0 * float((train_df["Type"] == 1).mean()), 3),
            "test": round(100.0 * float((test_df["Type"] == 1).mean()), 3),
        },
        "age_median_months": {
            "train": float(train_df["Age"].median()),
            "test": float(test_df["Age"].median()),
        },
        "fee_zero_pct": {
            "train": round(100.0 * float((train_df["Fee"] == 0).mean()), 3),
            "test": round(100.0 * float((test_df["Fee"] == 0).mean()), 3),
        },
        "photoamt_median": {
            "train": float(train_df["PhotoAmt"].median()),
            "test": float(test_df["PhotoAmt"].median()),
        },
        "sterilized_yes_pct": {
            "train": round(100.0 * float((train_df["Sterilized"] == 1).mean()), 3),
            "test": round(100.0 * float((test_df["Sterilized"] == 1).mean()), 3),
        },
        "vaccinated_yes_pct": {
            "train": round(100.0 * float((train_df["Vaccinated"] == 1).mean()), 3),
            "test": round(100.0 * float((test_df["Vaccinated"] == 1).mean()), 3),
        },
    }

    report: dict[str, Any] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "target_distribution": target_dist,
        "target_semantics_assessment": {
            "supports_ordinal_classification": True,
            "recommended_ordinal_metrics": [
                "Quadratic Weighted Kappa (QWK)",
                "Ordinal Log-Loss / Cumulative Link Cross-Entropy",
                "Expected Calibration Error across cumulative thresholds P(Y<=k)",
            ],
            "supports_exact_duration_regression": False,
            "supports_interval_right_censored_survival_interpretation": True,
            "censoring_notes": (
                "AdoptionSpeed defines discrete, unequal calendar intervals (0d, 1-7d, 8-30d, 31-90d) "
                "plus a right-censored category 4 (>100 days without observed adoption). Treating class labels "
                "or arbitrary bin midpoints as exact continuous days introduces bias; use ordinal classification "
                "or discrete-time / interval-censored survival models."
            ),
        },
        "categorical_breakdowns": {
            "Type": _target_breakdown_by_category(work, "Type", {1: "Dog", 2: "Cat"}),
            "Breed1_top15": _target_breakdown_by_category(work, "Breed1", breed_map, top_n=15),
            "is_mixed_breed": _target_breakdown_by_category(work, "is_mixed_breed"),
            "Gender": _target_breakdown_by_category(
                work, "Gender", {1: "Male", 2: "Female", 3: "Mixed (Group)"}
            ),
            "MaturitySize": _target_breakdown_by_category(
                work,
                "MaturitySize",
                {1: "Small", 2: "Medium", 3: "Large", 4: "Extra Large", 0: "Not Specified"},
            ),
            "FurLength": _target_breakdown_by_category(
                work, "FurLength", {1: "Short", 2: "Medium", 3: "Long", 0: "Not Specified"}
            ),
            "Color1": _target_breakdown_by_category(work, "Color1", color_map),
            "Health": _target_breakdown_by_category(
                work,
                "Health",
                {1: "Healthy", 2: "Minor Injury", 3: "Serious Injury", 0: "Not Specified"},
            ),
            "Vaccinated": _target_breakdown_by_category(
                work, "Vaccinated", {1: "Yes", 2: "No", 3: "Not Sure"}
            ),
            "Dewormed": _target_breakdown_by_category(
                work, "Dewormed", {1: "Yes", 2: "No", 3: "Not Sure"}
            ),
            "Sterilized": _target_breakdown_by_category(
                work, "Sterilized", {1: "Yes", 2: "No", 3: "Not Sure"}
            ),
            "State_top15": _target_breakdown_by_category(work, "State", state_map, top_n=15),
            "age_bucket": _target_breakdown_by_category(work, "age_bucket"),
            "fee_bucket": _target_breakdown_by_category(work, "fee_bucket"),
            "photo_bucket": _target_breakdown_by_category(work, "photo_bucket"),
            "quantity_bucket": _target_breakdown_by_category(work, "quantity_bucket"),
            "has_description": _target_breakdown_by_category(work, "has_description"),
        },
        "numeric_and_text_correlations": numeric_corr,
        "missingness": {
            "train": _missing_summary(train_df),
            "test": _missing_summary(test_df),
        },
        "train_test_shift_summary": train_test_shift,
        "sentiment_json_summary": {
            "train_files_parsed": int(len(sent_df)),
            "languages": dict(Counter(sent_df["language"].dropna().astype(str))),
            "score_quantiles": _numeric_quantiles(sent_valid["score"]),
            "magnitude_quantiles": _numeric_quantiles(sent_valid["magnitude"]),
            "spearman_score_vs_target": round(float(sent_corr_score.statistic), 4),
            "spearman_score_pvalue": float(sent_corr_score.pvalue),
            "spearman_magnitude_vs_target": round(float(sent_corr_mag.statistic), 4),
            "spearman_magnitude_pvalue": float(sent_corr_mag.pvalue),
        },
        "vision_metadata_summary": {
            "all_train_files_parsed": int(len(meta_df)),
            "primary_image_metadata_count": int(len(meta_primary)),
            "primary_label_count_quantiles": _numeric_quantiles(meta_primary["label_count"]),
            "primary_top_label_score_quantiles": _numeric_quantiles(
                meta_primary["top_label_score"]
            ),
            "primary_has_face_annotation_pct": round(
                100.0 * float(meta_primary["has_face_annotation"].mean()), 3
            ),
            "primary_has_crop_hint_pct": round(
                100.0 * float(meta_primary["has_crop_hint"].mean()), 3
            ),
            "primary_has_text_annotation_pct": round(
                100.0 * float(meta_primary["has_text_annotation"].mean()), 3
            ),
        },
        "image_characteristics_train": {
            "all_images_count": int(len(img_df)),
            "primary_images_count": int(len(primary_imgs)),
            "primary_width_quantiles": _numeric_quantiles(primary_imgs["width"]),
            "primary_height_quantiles": _numeric_quantiles(primary_imgs["height"]),
            "primary_aspect_ratio_quantiles": _numeric_quantiles(primary_imgs["aspect_ratio"]),
            "primary_file_size_bytes_quantiles": _numeric_quantiles(primary_imgs["size_bytes"]),
        },
        "rescuer_clustering_and_leakage": rescuer_summary,
        "pre_outcome_feature_audit": PRE_OUTCOME_FEATURE_AUDIT,
        "recommended_cv_strategy": {
            "method": "StratifiedGroupKFold(n_splits=5, group='RescuerID', stratify='AdoptionSpeed')",
            "seed": GLOBAL_SEED,
            "max_rescuer_overlap_across_folds": max_fold_rescuer_overlap,
            "folds": cv_report,
        },
    }

    save_json(ARTIFACTS_PRIVATE_DIR / "adoption_diagnostics.json", rescuer_priv)
    save_json(ARTIFACTS_PUBLIC_DIR / "eda_adoption.json", report)
    return report
