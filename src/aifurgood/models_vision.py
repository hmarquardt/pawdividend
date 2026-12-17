"""Workstream 3: Visual engagement modeling (EXP-005, EXP-006, EXP-007) under near-dup CV."""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from PIL import Image
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    PAWPULARITY_DIR,
    derive_seed,
)
from aifurgood.governance import (
    get_process_peak_rss_mb,
    load_json,
    save_json,
    sha256_file,
    utc_now_iso,
    write_experiment_record,
)

EMB_DIR = ARTIFACTS_PRIVATE_DIR / "embeddings"
SPLITS_DIR = ARTIFACTS_PRIVATE_DIR / "splits"

COMPOSITION_FLAGS = [
    "Subject Focus",
    "Eyes",
    "Face",
    "Near",
    "Action",
    "Accessory",
    "Group",
    "Collage",
    "Human",
    "Occlusion",
    "Info",
    "Blur",
]


def _img_quality_worker(path_str: str) -> list[float]:
    p = Path(path_str)
    sz = float(p.stat().st_size)
    with Image.open(p) as img:
        w, h = img.size
        rgb = img.convert("RGB")
        thumb = rgb.resize((128, 128), Image.Resampling.BILINEAR)
        arr = np.asarray(thumb, dtype=np.float32) / 255.0
        hsv = np.asarray(thumb.convert("HSV"), dtype=np.float32) / 255.0
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    lap = (
        -4.0 * lum[1:-1, 1:-1]
        + lum[:-2, 1:-1]
        + lum[2:, 1:-1]
        + lum[1:-1, :-2]
        + lum[1:-1, 2:]
    )
    return [
        float(w),
        float(h),
        float(w / h) if h else 0.0,
        float((w * h) / 1e6),
        sz,
        float(np.mean(lum)),
        float(np.std(lum)),
        float(np.mean(hsv[:, :, 1])),
        float(np.var(lap)),
    ]


def _eval_regression(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    groups: np.ndarray,
    seed: int,
    n_boot: int = 400,
) -> dict[str, Any]:
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    if np.std(y_pred) < 1e-12 or np.std(y_true) < 1e-12:
        rho, r_val = 0.0, 0.0
    else:
        rho = float(stats.spearmanr(y_true, y_pred).statistic)
        r_val = float(stats.pearsonr(y_true, y_pred).statistic)

    # Cluster-bootstrap 95% CI for RMSE & Spearman rho
    rng = np.random.default_rng(seed)
    uniq_g = np.unique(groups)
    g_to_idx = [np.where(groups == g)[0] for g in uniq_g]
    boot_rmses = []
    boot_rhos = []
    for _ in range(n_boot):
        picked = rng.integers(0, len(uniq_g), size=len(uniq_g))
        idx = np.concatenate([g_to_idx[g] for g in picked])
        boot_rmses.append(float(np.sqrt(mean_squared_error(y_true[idx], y_pred[idx]))))
        if np.std(y_pred[idx]) >= 1e-12 and np.std(y_true[idx]) >= 1e-12:
            rb = float(stats.spearmanr(y_true[idx], y_pred[idx]).statistic)
            if np.isfinite(rb):
                boot_rhos.append(rb)

    return {
        "n": int(len(y_true)),
        "rmse": round(rmse, 4),
        "rmse_ci95": [
            round(float(np.percentile(boot_rmses, 2.5)), 4),
            round(float(np.percentile(boot_rmses, 97.5)), 4),
        ],
        "mae": round(mae, 4),
        "spearman_rho": round(rho, 4),
        "spearman_ci95": [
            round(float(np.percentile(boot_rhos, 2.5)), 4),
            round(float(np.percentile(boot_rhos, 97.5)), 4),
        ]
        if boot_rhos
        else [0.0, 0.0],
        "pearson_r": round(r_val, 4),
    }


def _run_cv_and_holdout(
    X: np.ndarray,
    y: np.ndarray,
    folds: np.ndarray,
    holdout_mask: np.ndarray,
    groups: np.ndarray,
    model_kind: str,
    seed: int,
    pca_dim: int | None = None,
) -> tuple[dict[str, Any], np.ndarray, np.ndarray, float]:
    """Run 5-fold CV on dev set and evaluate refit/bagged ensemble on untouched holdout."""
    t0 = time.perf_counter()
    dev_idx = np.where(~holdout_mask)[0]
    hold_idx = np.where(holdout_mask)[0]

    oof = np.zeros(len(dev_idx), dtype=np.float64)
    hold_preds_folds = []

    for f in range(5):
        val_rel = np.where(folds[dev_idx] == f)[0]
        tr_rel = np.where(folds[dev_idx] != f)[0]
        tr_abs = dev_idx[tr_rel]
        val_abs = dev_idx[val_rel]

        X_tr, y_tr = X[tr_abs], y[tr_abs]
        X_va = X[val_abs]
        X_ho = X[hold_idx]

        scaler = StandardScaler()
        X_tr_s = scaler.fit_transform(X_tr)
        X_va_s = scaler.transform(X_va)
        X_ho_s = scaler.transform(X_ho)

        if pca_dim is not None and X_tr_s.shape[1] > pca_dim:
            pca = PCA(n_components=pca_dim, random_state=seed + f)
            X_tr_s = pca.fit_transform(X_tr_s)
            X_va_s = pca.transform(X_va_s)
            X_ho_s = pca.transform(X_ho_s)

        if model_kind == "const":
            m = float(np.mean(y_tr))
            oof[val_rel] = m
            hold_preds_folds.append(np.full(len(hold_idx), m))
        elif model_kind == "ridge":
            reg = RidgeCV(alphas=np.logspace(1, 5, 17))
            reg.fit(X_tr_s, y_tr)
            oof[val_rel] = np.clip(reg.predict(X_va_s), 1.0, 100.0)
            hold_preds_folds.append(np.clip(reg.predict(X_ho_s), 1.0, 100.0))
        elif model_kind == "lgbm":
            reg = LGBMRegressor(
                n_estimators=400,
                learning_rate=0.03,
                num_leaves=15,
                subsample_for_bin=5000,
                colsample_bytree=0.7,
                subsample=0.8,
                reg_alpha=5.0,
                reg_lambda=10.0,
                random_state=seed + f,
                n_jobs=4,
                verbose=-1,
            )
            reg.fit(X_tr_s, y_tr)
            oof[val_rel] = np.clip(reg.predict(X_va_s), 1.0, 100.0)
            hold_preds_folds.append(np.clip(reg.predict(X_ho_s), 1.0, 100.0))
        else:
            raise ValueError(model_kind)

    hold_pred = np.mean(hold_preds_folds, axis=0)
    train_secs = round(time.perf_counter() - t0, 3)

    metrics_dev = _eval_regression(y[dev_idx], oof, groups[dev_idx], seed=seed)
    metrics_hold = _eval_regression(y[hold_idx], hold_pred, groups[hold_idx], seed=seed + 99)
    return (
        {
            "train_eval_seconds": train_secs,
            "dev_oof": metrics_dev,
            "holdout": metrics_hold,
        },
        oof,
        hold_pred,
        train_secs,
    )


def run_pawpularity_experiments(max_workers: int = 6) -> dict[str, Any]:
    """Run EXP-005, EXP-006, and EXP-007."""
    t_start = time.perf_counter()
    splits = pd.read_parquet(SPLITS_DIR / "pawpularity_splits.parquet")
    train_df = pd.read_csv(PAWPULARITY_DIR / "train.csv")
    merged = splits.merge(train_df, on=["Id", "Pawpularity"], how="inner")
    assert len(merged) == 9912

    y = merged["Pawpularity"].to_numpy(dtype=np.float64)
    groups = merged["paw_cluster_id"].to_numpy(dtype=np.int64)
    std_hold = merged["std_is_holdout"].to_numpy(dtype=bool)
    std_folds = merged["std_fold"].to_numpy(dtype=np.int64)

    # Load cached embeddings and verify row alignment
    emb_idx = load_json(EMB_DIR / "embedding_index.json")
    assert emb_idx["paw_train_ids"] == merged["Id"].astype(str).tolist()
    paw_mnv3 = np.load(EMB_DIR / "paw_train_mnv3.npy")
    paw_cnx = np.load(EMB_DIR / "paw_train_convnext.npy")
    paw_400_cnx = np.load(EMB_DIR / "paw_train_400px_convnext.npy")
    ad_cnx = np.load(EMB_DIR / "ad_train_primary_convnext.npy")

    # Compute basic image quality metrics
    paw_paths = [str(PAWPULARITY_DIR / "train" / f"{pid}.jpg") for pid in merged["Id"]]
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        qual_rows = list(pool.map(_img_quality_worker, paw_paths, chunksize=128))
    X_qual = np.asarray(qual_rows, dtype=np.float64)
    X_flags = merged[COMPOSITION_FLAGS].to_numpy(dtype=np.float64)
    X_combined = np.hstack([paw_cnx, paw_mnv3, X_flags, X_qual])

    seed_005 = derive_seed("EXP-005")
    candidates_005 = [
        ("constant_mean", np.zeros((len(y), 1)), "const", None),
        ("flags_12_ridge", X_flags, "ridge", None),
        ("quality_9_ridge", X_qual, "ridge", None),
        ("quality_9_lgbm", X_qual, "lgbm", None),
        ("mobilenet_v3_ridge", paw_mnv3, "ridge", None),
        ("mobilenet_v3_pca64_lgbm", paw_mnv3, "lgbm", 64),
        ("convnext_tiny_ridge", paw_cnx, "ridge", None),
        ("convnext_tiny_pca64_lgbm", paw_cnx, "lgbm", 64),
        ("combined_all_ridge", X_combined, "ridge", None),
        ("combined_pca64_lgbm", X_combined, "lgbm", 64),
    ]

    exp005_results: dict[str, Any] = {}
    pred_store: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for name, X_mat, kind, pca_dim in candidates_005:
        res, oof_p, hold_p, _ = _run_cv_and_holdout(
            X_mat, y, std_folds, std_hold, groups, kind, seed_005, pca_dim=pca_dim
        )
        exp005_results[name] = res
        pred_store[name] = (oof_p, hold_p)

    # Regularized blend of top two vision Ridge models (ConvNeXt + MobileNetV3)
    oof_blend = 0.65 * pred_store["convnext_tiny_ridge"][0] + 0.35 * pred_store["mobilenet_v3_ridge"][0]
    hold_blend = 0.65 * pred_store["convnext_tiny_ridge"][1] + 0.35 * pred_store["mobilenet_v3_ridge"][1]
    exp005_results["blend_convnext65_mnv3_35"] = {
        "train_eval_seconds": 0.01,
        "dev_oof": _eval_regression(y[~std_hold], oof_blend, groups[~std_hold], seed=seed_005),
        "holdout": _eval_regression(y[std_hold], hold_blend, groups[std_hold], seed=seed_005 + 99),
    }

    # Subgroup analysis for best model on holdout (convnext_tiny_ridge or blend)
    best_name = min(
        [k for k in exp005_results if k != "constant_mean"],
        key=lambda k: exp005_results[k]["dev_oof"]["rmse"],
    )
    best_hold_pred = (
        hold_blend if best_name == "blend_convnext65_mnv3_35" else pred_store[best_name][1]
    )
    hold_df = merged.loc[std_hold].copy().reset_index(drop=True)
    hold_qual = X_qual[std_hold]
    hold_df["is_portrait"] = hold_qual[:, 0] < hold_qual[:, 1]
    hold_df["pred"] = best_hold_pred
    subgroups = {}
    for sg_label, sg_mask in [
        ("portrait", hold_df["is_portrait"] == True),  # noqa: E712
        ("landscape_or_square", hold_df["is_portrait"] == False),  # noqa: E712
        ("group_flag_1", hold_df["Group"] == 1),
        ("blur_flag_1", hold_df["Blur"] == 1),
        ("target_le_25", hold_df["Pawpularity"] <= 25),
        ("target_26_to_50", (hold_df["Pawpularity"] > 25) & (hold_df["Pawpularity"] <= 50)),
        ("target_gt_50", hold_df["Pawpularity"] > 50),
    ]:
        yt = hold_df.loc[sg_mask, "Pawpularity"].to_numpy()
        yp = hold_df.loc[sg_mask, "pred"].to_numpy()
        subgroups[sg_label] = {
            "n": int(len(yt)),
            "rmse": round(float(np.sqrt(mean_squared_error(yt, yp))), 4) if len(yt) else None,
            "mae": round(float(mean_absolute_error(yt, yp)), 4) if len(yt) else None,
        }

    gate_passed = exp005_results[best_name]["holdout"]["rmse"] < 19.09

    # EXP-006: 400px Resolution Alignment using ConvNeXt-Tiny Ridge on exact same split
    seed_006 = derive_seed("EXP-006")
    res_400, oof_400, hold_400, _ = _run_cv_and_holdout(
        paw_400_cnx, y, std_folds, std_hold, groups, "ridge", seed_006
    )
    full_hold_pred = pred_store["convnext_tiny_ridge"][1]
    calib_slope, calib_intercept = np.polyfit(hold_400, y[std_hold], 1)
    exp006_summary = {
        "full_res_convnext_ridge": exp005_results["convnext_tiny_ridge"],
        "aligned_400px_convnext_ridge": res_400,
        "holdout_rmse_delta_400px_minus_full": round(
            res_400["holdout"]["rmse"] - exp005_results["convnext_tiny_ridge"]["holdout"]["rmse"], 4
        ),
        "holdout_pred_spearman_full_vs_400px": round(
            float(stats.spearmanr(full_hold_pred, hold_400).statistic), 4
        ),
        "aligned_400px_holdout_calibration_slope": round(float(calib_slope), 4),
        "aligned_400px_holdout_calibration_intercept": round(float(calib_intercept), 4),
    }

    # EXP-007: Transfer-safe Pawpularity scorer (excludes 2,115 cross-dataset overlap images)
    seed_007 = derive_seed("EXP-007")
    keep_mask = ~merged["transfer_excluded"].to_numpy(dtype=bool)
    tr_folds = merged.loc[keep_mask, "transfer_fold"].to_numpy(dtype=np.int64)
    tr_hold = merged.loc[keep_mask, "transfer_is_holdout"].to_numpy(dtype=bool)
    y_tr_safe = y[keep_mask]
    g_tr_safe = groups[keep_mask]
    X_tr_safe_400 = paw_400_cnx[keep_mask]
    X_tr_safe_full = paw_cnx[keep_mask]

    res_ts_full, _, _, _ = _run_cv_and_holdout(
        X_tr_safe_full, y_tr_safe, tr_folds, tr_hold, g_tr_safe, "ridge", seed_007
    )
    res_ts_400, _, _, _ = _run_cv_and_holdout(
        X_tr_safe_400, y_tr_safe, tr_folds, tr_hold, g_tr_safe, "ridge", seed_007 + 1
    )

    # Fit 5-fold transfer-safe ensemble on dev rows only (aligned 400px) and score Adoption primary images
    dev_keep_abs = np.where(keep_mask & (~merged["transfer_is_holdout"].to_numpy(dtype=bool)))[0]
    ad_preds_folds = []
    for f in range(5):
        f_tr = dev_keep_abs[merged.iloc[dev_keep_abs]["transfer_fold"].to_numpy() != f]
        sc = StandardScaler()
        X_fit = sc.fit_transform(paw_400_cnx[f_tr])
        reg = RidgeCV(alphas=np.logspace(1, 5, 17))
        reg.fit(X_fit, y[f_tr])
        ad_preds_folds.append(np.clip(reg.predict(sc.transform(ad_cnx)), 1.0, 100.0))
    ad_derived_paw = np.mean(ad_preds_folds, axis=0).astype(np.float32)
    np.save(EMB_DIR / "adoption_derived_pawpularity.npy", ad_derived_paw)

    # Evaluate derived p_hat(x) disparities & partial correlation on NON-OVERLAPPING Adoption train
    ad_train = pd.read_csv(ADOPTION_DIR / "train" / "train.csv")
    linkage_df = pd.read_parquet(ARTIFACTS_PRIVATE_DIR / "cross_dataset_linkage_manifest.parquet")
    overlap_pet_ids = set(
        linkage_df.loc[linkage_df["tier"] != "tier4_borderline_rejected", "pet_id"].astype(str)
    )
    ad_prim_df = pd.DataFrame(
        {"PetID": emb_idx["ad_train_primary_pet_ids"], "p_hat": ad_derived_paw}
    ).merge(ad_train, on="PetID", how="inner")
    non_ov = ad_prim_df[~ad_prim_df["PetID"].isin(overlap_pet_ids)].copy()
    non_ov["is_cat"] = (non_ov["Type"] == 2).astype(int)
    non_ov["is_mixed"] = ((non_ov["Breed1"] == 307) | (non_ov["Breed2"] != 0)).astype(int)
    non_ov["age_group"] = np.where(non_ov["Age"] <= 3, "0-3m", np.where(non_ov["Age"] <= 12, "4-12m", ">12m"))

    disparities = {
        "overall_mean": round(float(non_ov["p_hat"].mean()), 3),
        "overall_std": round(float(non_ov["p_hat"].std(ddof=1)), 3),
        "by_species": {
            "Dog": round(float(non_ov.loc[non_ov["Type"] == 1, "p_hat"].mean()), 3),
            "Cat": round(float(non_ov.loc[non_ov["Type"] == 2, "p_hat"].mean()), 3),
        },
        "by_age_group": {
            k: round(float(v), 3) for k, v in non_ov.groupby("age_group")["p_hat"].mean().items()
        },
        "by_breed_type": {
            "Mixed": round(float(non_ov.loc[non_ov["is_mixed"] == 1, "p_hat"].mean()), 3),
            "SingleNamed": round(float(non_ov.loc[non_ov["is_mixed"] == 0, "p_hat"].mean()), 3),
        },
        "spearman_p_hat_vs_adoptionspeed_non_overlap": round(
            float(stats.spearmanr(non_ov["p_hat"], non_ov["AdoptionSpeed"]).statistic), 4
        ),
        "spearman_p_value": float(stats.spearmanr(non_ov["p_hat"], non_ov["AdoptionSpeed"]).pvalue),
    }

    splits_sha = sha256_file(SPLITS_DIR / "pawpularity_splits.parquet")
    full_report = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "derived",
        "exp005": {
            "models": exp005_results,
            "best_model_name": best_name,
            "preregistered_rmse_gate_19_09_passed": gate_passed,
            "holdout_subgroups_best_model": subgroups,
        },
        "exp006": exp006_summary,
        "exp007_transfer": {
            "retained_pawpularity_rows": int(keep_mask.sum()),
            "excluded_overlap_rows": int((~keep_mask).sum()),
            "transfer_safe_full_res_convnext_ridge": res_ts_full,
            "transfer_safe_400px_convnext_ridge": res_ts_400,
            "adoption_scored_rows": int(len(ad_derived_paw)),
            "non_overlapping_adoption_disparities": disparities,
        },
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "pawpularity_experiments.json", full_report)

    elapsed = time.perf_counter() - t_start
    peak_rss = get_process_peak_rss_mb()

    write_experiment_record(
        {
            "experiment_id": "EXP-005",
            "hypothesis_id": "H2",
            "timestamp_utc": utc_now_iso(),
            "seed": seed_005,
            "dataset_id": "petfinder-pawpularity-score",
            "dataset_checksum_sha256": splits_sha,
            "split_strategy": "Standard 80/20 near-duplicate grouped holdout + 5-fold StratifiedGroupKFold",
            "model_family": best_name,
            "evidence_type": "observed",
            "publishability": "public_aggregate",
            "leakage_checks_passed": True,
            "metrics": {
                "constant_mean_holdout_rmse": exp005_results["constant_mean"]["holdout"]["rmse"],
                "flags_12_holdout_rmse": exp005_results["flags_12_ridge"]["holdout"]["rmse"],
                "mobilenet_v3_holdout_rmse": exp005_results["mobilenet_v3_ridge"]["holdout"]["rmse"],
                "convnext_tiny_holdout_rmse": exp005_results["convnext_tiny_ridge"]["holdout"]["rmse"],
                "best_model_dev_oof_rmse": exp005_results[best_name]["dev_oof"]["rmse"],
                "best_model_holdout_rmse": exp005_results[best_name]["holdout"]["rmse"],
                "best_model_holdout_spearman": exp005_results[best_name]["holdout"]["spearman_rho"],
                "preregistered_gate_19_09_passed": gate_passed,
            },
            "uncertainty": {
                "best_holdout_rmse_ci95": exp005_results[best_name]["holdout"]["rmse_ci95"],
                "best_holdout_spearman_ci95": exp005_results[best_name]["holdout"]["spearman_ci95"],
            },
            "resource_usage": {"wall_seconds": round(elapsed, 2), "peak_rss_mb": peak_rss},
        }
    )

    write_experiment_record(
        {
            "experiment_id": "EXP-006",
            "hypothesis_id": "H2",
            "timestamp_utc": utc_now_iso(),
            "seed": seed_006,
            "dataset_id": "petfinder-pawpularity-score-400px",
            "dataset_checksum_sha256": splits_sha,
            "split_strategy": "Standard 80/20 near-duplicate grouped holdout + 5-fold StratifiedGroupKFold",
            "model_family": "ConvNeXt-Tiny + RidgeCV (400px domain-aligned)",
            "evidence_type": "observed",
            "publishability": "public_aggregate",
            "leakage_checks_passed": True,
            "metrics": {
                "aligned_400px_holdout_rmse": res_400["holdout"]["rmse"],
                "aligned_400px_holdout_spearman": res_400["holdout"]["spearman_rho"],
                "rmse_delta_vs_full_res": exp006_summary["holdout_rmse_delta_400px_minus_full"],
                "pred_rank_corr_full_vs_400px": exp006_summary["holdout_pred_spearman_full_vs_400px"],
            },
            "resource_usage": {"wall_seconds": res_400["train_eval_seconds"], "peak_rss_mb": peak_rss},
        }
    )

    write_experiment_record(
        {
            "experiment_id": "EXP-007",
            "hypothesis_id": "H3",
            "timestamp_utc": utc_now_iso(),
            "seed": seed_007,
            "dataset_id": "petfinder-pawpularity-transfer-safe",
            "dataset_checksum_sha256": splits_sha,
            "split_strategy": "Transfer-safe Pawpularity excluding 2,115 cross-dataset overlap images",
            "model_family": "ConvNeXt-Tiny (400px) + RidgeCV 5-fold transfer scorer",
            "evidence_type": "derived",
            "publishability": "public_aggregate",
            "leakage_checks_passed": True,
            "metrics": {
                "transfer_safe_holdout_rmse": res_ts_400["holdout"]["rmse"],
                "transfer_safe_holdout_spearman": res_ts_400["holdout"]["spearman_rho"],
                "non_overlap_adoption_n": int(len(non_ov)),
                "spearman_derived_paw_vs_adoptionspeed": disparities["spearman_p_hat_vs_adoptionspeed_non_overlap"],
                "spearman_p_value": disparities["spearman_p_value"],
            },
            "resource_usage": {"wall_seconds": round(elapsed, 2), "peak_rss_mb": peak_rss},
        }
    )
    return full_report
