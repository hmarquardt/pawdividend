#!/usr/bin/env python3
"""Phase 6A.1 — harmonize Austin, Sonoma, Long Beach, Louisville and Dallas episodes.

Creates local derived parquet (gitignored data/derived) with a common schema and
writes aggregate audit/inventory JSON (no row-level identifiers). Preserves Austin
protocol: fit <2020, eval 2021-2022, 2023-2025 excluded. Other shelters use
chronological fit/eval windows documented in the output.
"""
from __future__ import annotations

import hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "external"
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "artifacts" / "public" / "phase6a1_harmonization_audit.json"
DERIVED.mkdir(parents=True, exist_ok=True); OUT.parent.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "src"))
from aifurgood.austin_validation import _construct_episodes  # noqa: E402

COMMON_EVENTS = ["Adoption", "Transfer", "Return_to_Owner", "Euthanasia_Died", "Other_Exit", "Censored"]
AGE_BINS = [-2, -0.01, 3.0, 12.0, 36.0, 84.0, 10000.0]
AGE_LABELS = ["Unknown", "0-3m", "4-12m", "13-36m", "37-84m", ">84m"]

def hash_key(shelter: str, val) -> str:
    return hashlib.sha256(f"{shelter}|{val}".encode("utf-8")).hexdigest()[:16]

def map_intake_type(v) -> str:
    if pd.isna(v): return "Unknown"
    s = str(v).strip().upper()
    if "STRAY" in s: return "Stray"
    if "OWNER SUR" in s or "OWNER SURRENDER" in s or "OWNER SURR" in s: return "Owner_Surrender"
    if s in ("", "NAN", "UNKNOWN", "NONE"): return "Unknown"
    return "Other"

def map_condition(v, mode: str = "default") -> str:
    if pd.isna(v): return "Unknown"
    s = str(v).strip().upper()
    if s in ("", "NAN", "UNKNOWN", "NONE"): return "Unknown"
    if "NORMAL" in s or "HEALTHY" in s or "WNL" in s: return "Normal"
    if "INJUR" in s: return "Injured"
    if "SICK" in s or "TREATABLE" in s or "UNTREATABLE" in s or "UNHEALTHY" in s or "MEDICAL" in s or "ILL" in s:
        return "Sick_or_Medical"
    if "DECEAS" in s or "DEAD" in s: return "Other"
    return "Other"

def normalize_age(months: pd.Series) -> pd.Series:
    x = pd.to_numeric(months, errors="coerce")
    x = x.where((x >= 0) & (x <= 400))
    return x

def age_band(age: pd.Series) -> pd.Series:
    return pd.cut(age.fillna(-1), bins=AGE_BINS, labels=AGE_LABELS).astype(str)

def finish_common(df: pd.DataFrame, shelter: str, cutoff: pd.Timestamp) -> pd.DataFrame:
    df = df.copy()
    df["shelter"] = shelter
    df["animal_type"] = df["animal_type"].astype(str).str.title().replace({"Dog": "Dog", "Cat": "Cat"})
    df = df[df["animal_type"].isin(["Dog", "Cat"])].copy()
    df["intake_date"] = pd.to_datetime(df["intake_date"], errors="coerce", utc=True)
    df["outcome_date"] = pd.to_datetime(df["outcome_date"], errors="coerce", utc=True)
    df = df[df["intake_date"].notna()].copy()
    df["outcome_date"] = df["outcome_date"].where(df["outcome_date"].notna())
    # For missing outcome, censor at cutoff; else compute days
    df["los_days"] = np.where(df["outcome_date"].notna(), (df["outcome_date"] - df["intake_date"]).dt.total_seconds() / 86400.0, (cutoff - df["intake_date"]).dt.total_seconds() / 86400.0)
    df["los_days"] = df["los_days"].clip(lower=0.0)
    df["event"] = df["event"].fillna("Censored")
    df.loc[df["outcome_date"].isna(), "event"] = "Censored"
    df["age_months"] = normalize_age(df["age_months"])
    df["age_band"] = age_band(df["age_months"])
    df["intake_type_h"] = df["intake_type_h"].map(map_intake_type)
    df["intake_condition_h"] = df["intake_condition_h"].map(map_condition)
    df["is_mixed_breed"] = pd.to_numeric(df["is_mixed_breed"], errors="coerce")
    df["neutered_at_intake"] = pd.to_numeric(df["neutered_at_intake"], errors="coerce")
    df["complete84"] = (df["event"] != "Censored") | (df["los_days"] >= 84.0)
    keep = ["shelter", "animal_key", "intake_date", "outcome_date", "los_days", "event", "animal_type",
            "age_months", "age_band", "is_mixed_breed", "neutered_at_intake", "intake_type_h", "intake_condition_h", "complete84"]
    return df[keep].copy()


def load_austin() -> tuple[pd.DataFrame, dict]:
    in_df = pd.read_csv(EXT / "austin_animal_center" / "aac_intakes_2013_2025.csv", low_memory=False)
    if "name" not in in_df.columns:  # sanitised snapshot omits pet names; has_name is not used downstream
        in_df["name"] = ""
    out_df = pd.read_csv(EXT / "austin_animal_center" / "aac_outcomes_2013_2025.csv", low_memory=False)
    ep, audit = _construct_episodes(in_df, out_df)
    ep = ep[ep["animal_type"].isin(["Dog", "Cat"])].copy()
    ep = ep[ep["intake_dt"] < pd.Timestamp("2023-01-01", tz="UTC")].copy()
    ev_map = {"Adoption": "Adoption", "Transfer": "Transfer", "Return_to_Owner": "Return_to_Owner", "Euthanasia_Died": "Euthanasia_Died", "Other_Exit": "Other_Exit", "Right_Censored": "Censored"}
    df = pd.DataFrame({
        "animal_key": [hash_key("austin", x) for x in ep["animal_id"]],
        "intake_date": ep["intake_dt"],
        "outcome_date": ep["intake_dt"] + pd.to_timedelta(ep["los_days"], unit="D"),
        "event": ep["competing_event"].map(ev_map).fillna("Other_Exit"),
        "animal_type": ep["animal_type"],
        "age_months": ep["age_months"],
        "is_mixed_breed": ep["breed"].str.contains("Mix|/", case=False, na=False).astype(float),
        "neutered_at_intake": ep["sex_upon_intake"].str.contains("Spayed|Neutered", case=False, na=False).astype(float),
        "intake_type_h": ep["intake_type"],
        "intake_condition_h": ep["intake_condition"],
    })
    df.loc[df["event"] == "Censored", "outcome_date"] = pd.NaT
    cutoff = ep["intake_dt"].max() + pd.Timedelta(days=1)
    common = finish_common(df, "austin", cutoff)
    # preserve Austin protocol periods
    common["period"] = "excluded"
    common.loc[common["intake_date"] < pd.Timestamp("2020-01-01", tz="UTC"), "period"] = "fit"
    eval_mask = (common["intake_date"] >= pd.Timestamp("2021-01-01", tz="UTC")) & (common["intake_date"] < pd.Timestamp("2023-01-01", tz="UTC")) & common["complete84"]
    common.loc[eval_mask, "period"] = "eval"
    return common, {"episode_audit": audit}


def load_sonoma() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(EXT / "sonoma_animal_shelter" / "sonoma_animal_shelter_intake_outcome.csv", low_memory=False)
    rawn = len(raw)
    raw["intake_date"] = pd.to_datetime(raw["intake_date"], errors="coerce", utc=True)
    raw["outcome_date"] = pd.to_datetime(raw["outcome_date"], errors="coerce", utc=True)
    raw["dob"] = pd.to_datetime(raw["date_of_birth"], errors="coerce", utc=True)
    raw = raw[raw["intake_date"].notna() & raw["type"].isin(["DOG", "CAT"])].copy()
    cutoff = max(raw["intake_date"].max(), raw["outcome_date"].max()) + pd.Timedelta(days=1)
    def ev(v):
        if pd.isna(v): return "Censored"
        s = str(v).strip().upper()
        if s == "ADOPTION": return "Adoption"
        if s in ("TRANSFER", "TRANSPORT"): return "Transfer"
        if s in ("RETURN TO OWNER", "RTOS"): return "Return_to_Owner"
        if s in ("EUTHANIZE", "DIED", "DISPOSAL"): return "Euthanasia_Died"
        return "Other_Exit"
    age = (raw["intake_date"] - raw["dob"]).dt.total_seconds() / (86400.0 * 30.4375)
    df = pd.DataFrame({
        "animal_key": [hash_key("sonoma", x) for x in raw["id"]],
        "intake_date": raw["intake_date"], "outcome_date": raw["outcome_date"],
        "event": raw["outcome_type"].map(ev), "animal_type": raw["type"].str.title(),
        "age_months": age,
        "is_mixed_breed": raw["breed"].str.contains("MIX", case=False, na=False).astype(float),
        "neutered_at_intake": raw["sex"].str.contains("Neutered|Spayed", case=False, na=False).astype(float),
        "intake_type_h": raw["intake_type"], "intake_condition_h": raw["intake_condition"],
    })
    common = finish_common(df, "sonoma", cutoff)
    common["period"] = "excluded"
    fit_end = pd.Timestamp("2023-01-01", tz="UTC"); eval_start = fit_end; eval_end = pd.Timestamp("2025-07-01", tz="UTC")
    common.loc[common["intake_date"] < fit_end, "period"] = "fit"
    common.loc[(common["intake_date"] >= eval_start) & (common["intake_date"] < eval_end) & common["complete84"], "period"] = "eval"
    return common, {"raw_rows": int(rawn), "dog_cat_rows": int(len(raw)), "cutoff": str(cutoff), "fit_window": "<2023-01-01", "eval_window": "2023-01-01..2025-06-30 (complete 84d)"}


def load_long_beach() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(EXT / "long_beach_animal_shelter" / "long_beach_animal_shelter_intakes_outcomes.csv", low_memory=False)
    rawn = len(raw)
    raw["intake_date"] = pd.to_datetime(raw["intake_date"], errors="coerce", utc=True)
    raw["outcome_date"] = pd.to_datetime(raw["outcome_date"], errors="coerce", utc=True)
    raw["dob"] = pd.to_datetime(raw["dob"], errors="coerce", utc=True)
    raw = raw[raw["intake_date"].notna() & raw["animal_type"].isin(["DOG", "CAT"])].copy()
    cutoff = max(raw["intake_date"].max(), raw["outcome_date"].max()) + pd.Timedelta(days=1)
    def ev(v):
        if pd.isna(v): return "Censored"
        s = str(v).strip().upper()
        if "ADOPTION" in s: return "Adoption"
        if s in ("RESCUE", "TRANSFER", "TRANSPORT", "RETURN TO RESCUE", "HOMEFIRST", "SHELTER, NEUTER, RETURN", "COMMUNITY CAT", "RETURN TO WILD HABITAT", "TRAP, NEUTER, RELEASE"):
            return "Transfer"
        if s == "RETURN TO OWNER": return "Return_to_Owner"
        if s in ("EUTHANASIA", "DIED", "DISPOSAL"): return "Euthanasia_Died"
        return "Other_Exit"
    age = (raw["intake_date"] - raw["dob"]).dt.total_seconds() / (86400.0 * 30.4375)
    df = pd.DataFrame({
        "animal_key": [hash_key("long_beach", x) for x in raw["kennel_identity"]],
        "intake_date": raw["intake_date"], "outcome_date": raw["outcome_date"],
        "event": raw["outcome_type"].map(ev), "animal_type": raw["animal_type"].str.title(),
        "age_months": age,
        "is_mixed_breed": np.nan,  # no breed field in Long Beach schema
        "neutered_at_intake": raw["sex"].str.contains("Neutered|Spayed", case=False, na=False).astype(float),
        "intake_type_h": raw["intake_type"], "intake_condition_h": raw["intake_cond"],
    })
    common = finish_common(df, "long_beach", cutoff)
    common["period"] = "excluded"
    fit_end = pd.Timestamp("2024-01-01", tz="UTC")
    common.loc[common["intake_date"] < fit_end, "period"] = "fit"
    common.loc[(common["intake_date"] >= fit_end) & (common["intake_date"] < pd.Timestamp("2026-01-01", tz="UTC")) & common["complete84"], "period"] = "eval"
    return common, {"raw_rows": int(rawn), "dog_cat_rows": int(len(raw)), "cutoff": str(cutoff), "fit_window": "<2024-01-01", "eval_window": "2024-01-01..2025-12-31 (complete 84d)", "note": "no breed field; mixed indicator missing for all"}


def load_louisville() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(EXT / "louisville_animal_services" / "louisville_animal_services_intake_outcome.csv", low_memory=False)
    rawn = len(raw)
    raw["intake_date"] = pd.to_datetime(raw["indate"], errors="coerce", utc=True)
    raw["outcome_date"] = pd.to_datetime(raw["outdate"], errors="coerce", utc=True)
    raw = raw[raw["intake_date"].notna() & raw["animaltype"].isin(["DOG", "CAT"])].copy()
    cutoff = max(raw["intake_date"].max(), raw["outcome_date"].max()) + pd.Timedelta(days=1)
    def ev(v):
        if pd.isna(v): return "Censored"
        s = str(v).strip().upper()
        if s == "ADOPTION": return "Adoption"
        if s in ("TRANSFER", "TRANSPORT"): return "Transfer"
        if s == "RTO": return "Return_to_Owner"
        if s in ("EUTH", "DIED", "DISPOSAL"): return "Euthanasia_Died"
        return "Other_Exit"
    df = pd.DataFrame({
        "animal_key": [hash_key("louisville", x) for x in raw["animalid"]],
        "intake_date": raw["intake_date"], "outcome_date": raw["outcome_date"],
        "event": raw["outtype"].map(ev), "animal_type": raw["animaltype"].str.title(),
        "age_months": np.nan,  # no age/DOB field in Louisville schema
        "is_mixed_breed": raw["breed"].str.contains("MIX", case=False, na=False).astype(float),
        "neutered_at_intake": raw["sex"].isin(["N", "S"]).astype(float),
        "intake_type_h": raw["intype"], "intake_condition_h": np.nan,  # no condition field
    })
    common = finish_common(df, "louisville", cutoff)
    common["period"] = "excluded"
    fit_end = pd.Timestamp("2025-01-01", tz="UTC")
    common.loc[common["intake_date"] < fit_end, "period"] = "fit"
    common.loc[(common["intake_date"] >= fit_end) & (common["intake_date"] < pd.Timestamp("2026-07-01", tz="UTC")) & common["complete84"], "period"] = "eval"
    return common, {"raw_rows": int(rawn), "dog_cat_rows": int(len(raw)), "cutoff": str(cutoff), "fit_window": "<2025-01-01", "eval_window": "2025-01-01..2026-06-30 (complete 84d)", "note": "no age/sex? sex present; no age/condition fields"}


def load_dallas() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(EXT / "dallas_animal_services" / "dallas_animal_services_dogs_cats_fy2019_2026.csv", low_memory=False)
    rawn = len(raw); raw = raw.drop_duplicates().copy()
    dedup = len(raw)
    raw["intake_date"] = pd.to_datetime(raw["intake_date"], errors="coerce", format="mixed", utc=True)
    raw["outcome_date"] = pd.to_datetime(raw["outcome_date"], errors="coerce", format="mixed", utc=True)
    raw = raw[raw["intake_date"].notna() & raw["animal_type"].isin(["DOG", "CAT"])].copy()
    # Activity/outcome semantics: keep terminal/administrative outcomes; drop intermediate FOSTER/TREATMENT rows
    def ev(v):
        if pd.isna(v): return None
        s = str(v).strip().upper()
        if s == "ADOPTION": return "Adoption"
        if s == "RETURNED TO OWNER": return "Return_to_Owner"
        if s == "TRANSFER": return "Transfer"
        if s in ("EUTHANIZED", "DIED", "DISPOSAL", "DEAD ON ARRIVAL"): return "Euthanasia_Died"
        if s in ("TNR", "SNR", "LOST EXP", "FOUND EXP", "CLOSED", "OTHER", "MISSING"): return "Other_Exit"
        if s in ("FOSTER", "TREATMENT"): return None  # intermediate / non-terminal; dropped from Dallas episodes
        return "Other_Exit"
    raw["event"] = raw["outcome_type"].map(ev)
    dropped_intermediate = int((raw["event"].isna() & raw["outcome_type"].notna() & raw["outcome_date"].notna()).sum())
    raw = raw[(raw["event"].notna()) | (raw["outcome_date"].isna())].copy()
    raw["event"] = raw["event"].fillna("Censored")
    cutoff = max(raw["intake_date"].max(), raw["outcome_date"].max() if raw["outcome_date"].notna().any() else raw["intake_date"].max()) + pd.Timedelta(days=1)
    df = pd.DataFrame({
        "animal_key": [hash_key("dallas", x) for x in raw["animal_id"]],
        "intake_date": raw["intake_date"], "outcome_date": raw["outcome_date"],
        "event": raw["event"], "animal_type": raw["animal_type"].str.title(),
        "age_months": np.nan,  # no age field in Dallas schema
        "is_mixed_breed": raw["animal_breed"].str.contains("MIX", case=False, na=False).astype(float),
        "neutered_at_intake": np.nan,  # no sex field
        "intake_type_h": raw["intake_type"], "intake_condition_h": raw["intake_condition"],
    })
    common = finish_common(df, "dallas", cutoff)
    common["period"] = "excluded"
    fit_end = pd.Timestamp("2024-01-01", tz="UTC")
    common.loc[common["intake_date"] < fit_end, "period"] = "fit"
    common.loc[(common["intake_date"] >= fit_end) & (common["intake_date"] < pd.Timestamp("2025-07-01", tz="UTC")) & common["complete84"], "period"] = "eval"
    return common, {"raw_rows": int(rawn), "after_dedup": int(dedup), "dog_cat_rows": int(len(raw)), "dropped_intermediate_foster_treatment": dropped_intermediate, "cutoff": str(cutoff), "fit_window": "<2024-01-01", "eval_window": "2024-01-01..2025-06-30 (complete 84d)", "note": "activity-based dataset; FOSTER/TREATMENT outcome rows dropped as non-terminal; no age/sex fields"}


def summarize(df: pd.DataFrame, shelter: str) -> dict:
    sub = df[df["shelter"] == shelter]
    out = {"shelter": shelter, "episodes": int(len(sub)), "fit": int((sub["period"] == "fit").sum()), "eval": int((sub["period"] == "eval").sum())}
    if len(sub):
        out.update({
            "date_min": str(sub["intake_date"].min()), "date_max": str(sub["intake_date"].max()),
            "events": sub["event"].value_counts().to_dict(),
            "species": sub["animal_type"].value_counts().to_dict(),
            "missing_pct": {c: round(float(sub[c].isna().mean() * 100), 1) for c in ["age_months", "is_mixed_breed", "neutered_at_intake", "intake_type_h", "intake_condition_h"]},
            "age_bands": sub["age_band"].value_counts().to_dict(),
        })
    return out


def main() -> int:
    parts = []; audits = {}
    for name, fn in (("austin", load_austin), ("sonoma", load_sonoma), ("long_beach", load_long_beach), ("louisville", load_louisville), ("dallas", load_dallas)):
        print("[harmonize]", name, flush=True)
        df, audit = fn(); parts.append(df); audits[name] = audit
    all_df = pd.concat(parts, ignore_index=True)
    # global animal_key unique per shelter already; add unique id per row
    all_df["episode_id"] = np.arange(len(all_df))
    out_parquet = DERIVED / "phase6a1_harmonized_episodes.parquet"
    all_df.to_parquet(out_parquet, index=False)
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": "Harmonized local episodes; raw/derived data are gitignored. Aggregate audit only; animal keys are hashed.",
        "common_schema": [c for c in all_df.columns if c != "episode_id"],
        "event_map": {"Adoption": "recorded adoption", "Transfer": "transfer/rescue/other placement", "Return_to_Owner": "RTO", "Euthanasia_Died": "euthanasia/died/disposal", "Other_Exit": "other administrative exit", "Censored": "missing outcome or still in care at cutoff"},
        "shelters": [summarize(all_df, s) for s in ["austin", "sonoma", "long_beach", "louisville", "dallas"]],
        "load_audits": audits,
        "total_rows": int(len(all_df)),
    }
    OUT.write_text(json.dumps(summary, indent=2, default=str) + "\n")
    print("wrote", out_parquet, "rows", len(all_df))
    for s in summary["shelters"]:
        print(s["shelter"], "episodes", s["episodes"], "fit", s["fit"], "eval", s["eval"], "missing", s.get("missing_pct"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
