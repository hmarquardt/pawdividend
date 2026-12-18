#!/usr/bin/env python3
"""Phase 6A.1 — reproducible acquisition of public multi-shelter datasets.

Downloads Sonoma, Long Beach, Louisville and Dallas shelter data locally under
data/external/ (gitignored), writes source manifests with SHA-256 checksums.
Uses curl subprocess (system CA store). No PetFinder.my endpoints or restricted data.
"""
from __future__ import annotations

import csv, hashlib, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "external"
UA = "PawDividend-Phase6A1-DatasetAcquisition/1.0"


def curl(url: str, dest: Path, timeout: int = 180) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run([
        "curl", "-fsSL", "--retry", "3", "--retry-delay", "2", "-m", str(timeout),
        "-A", UA, "-o", str(dest), url,
    ], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"curl failed ({proc.returncode}) for {url}: {proc.stderr[-500:]}")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_source(dirpath: Path, payload: dict) -> None:
    payload = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), **payload}
    (dirpath / "SOURCE.json").write_text(json.dumps(payload, indent=2) + "\n")


def acquire_sonoma() -> dict:
    folder = EXT / "sonoma_animal_shelter"; folder.mkdir(parents=True, exist_ok=True)
    meta_url = "https://data.sonomacounty.ca.gov/api/views/924a-vesw.json"
    csv_url = "https://data.sonomacounty.ca.gov/resource/924a-vesw.csv?$limit=100000"
    meta = folder / "sonoma_924a-vesw_metadata.json"; data = folder / "sonoma_animal_shelter_intake_outcome.csv"
    curl(meta_url, meta); curl(csv_url, data)
    meta_d = json.loads(meta.read_text())
    info = {
        "name": meta_d.get("name"), "source_page": "https://data.sonomacounty.ca.gov/d/924a-vesw",
        "url_csv": csv_url, "url_metadata": meta_url, "license_field": meta_d.get("licenseId") or "none stated",
        "attribution": meta_d.get("attribution"), "columns": [c["name"] for c in meta_d.get("columns", [])],
        "files": {data.name: {"bytes": data.stat().st_size, "sha256": sha256(data)},
                  meta.name: {"bytes": meta.stat().st_size, "sha256": sha256(meta)}},
    }
    write_source(folder, {"shelter": "sonoma", **info})
    return {"shelter": "sonoma", **info}


def acquire_long_beach() -> dict:
    folder = EXT / "long_beach_animal_shelter"; folder.mkdir(parents=True, exist_ok=True)
    meta_url = "https://data.longbeach.gov/api/explore/v2.1/catalog/datasets/animal-shelter-intakes-and-outcomes"
    csv_url = "https://data.longbeach.gov/api/explore/v2.1/catalog/datasets/animal-shelter-intakes-and-outcomes/exports/csv?delimiter=%2C&list_separator=%2C&quote_all=false&with_bom=true"
    meta = folder / "long_beach_metadata.json"; data = folder / "long_beach_animal_shelter_intakes_outcomes.csv"
    curl(meta_url, meta); curl(csv_url, data)
    meta_d = json.loads(meta.read_text()); md = meta_d.get("metas", {}).get("default", {})
    info = {
        "name": md.get("title"), "source_page": "https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/",
        "url_csv": csv_url, "url_metadata": meta_url, "license": md.get("license"), "license_url": md.get("license_url"),
        "publisher": md.get("publisher"), "columns": [f["name"] for f in meta_d.get("fields", [])],
        "files": {data.name: {"bytes": data.stat().st_size, "sha256": sha256(data)},
                  meta.name: {"bytes": meta.stat().st_size, "sha256": sha256(meta)}},
    }
    write_source(folder, {"shelter": "long_beach", **info})
    return {"shelter": "long_beach", **info}


def acquire_louisville() -> dict:
    folder = EXT / "louisville_animal_services"; folder.mkdir(parents=True, exist_ok=True)
    base = "https://services1.arcgis.com/79kfd2K6fskCAkyg/arcgis/rest/services/Animal_IO_Data/FeatureServer/0"
    meta_url = base + "?f=json"
    meta = folder / "louisville_feature_metadata.json"; data = folder / "louisville_animal_services_intake_outcome.csv"
    curl(meta_url, meta)
    count_url = base + "/query?where=1%3D1&returnCountOnly=true&f=json"
    count_dest = folder / "_count.json"; curl(count_url, count_dest)
    total = int(json.loads(count_dest.read_text())["count"]); count_dest.unlink(missing_ok=True)
    rows = []; offset = 0; page = 1000
    while offset < total:
        url = base + f"/query?where=1%3D1&outFields=*&returnGeometry=false&resultOffset={offset}&resultRecordCount={page}&f=json&orderByFields=ObjectId"
        tmp = folder / "_page.json"; curl(url, tmp, timeout=120)
        d = json.loads(tmp.read_text())
        feats = d.get("features", [])
        if not feats:
            break
        rows.extend(f["attributes"] for f in feats)
        offset += len(feats)
        if offset % 10000 == 0:
            print(f"  louisville {offset}/{total}", flush=True)
    tmp.unlink(missing_ok=True)
    if rows:
        keys = list(rows[0].keys())
        with data.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    meta_d = json.loads(meta.read_text())
    info = {
        "name": meta_d.get("name"), "source_page": "https://louisville-metro-opendata-lojic.hub.arcgis.com/datasets/LOJIC::louisville-metro-ky-animal-service-intake-and-outcome/about",
        "url_featureserver": base, "license": "PDDL (Open Data Commons Public Domain Dedication and License) per terms page",
        "attribution": "Louisville Metro Government Open Data (attribution optional)",
        "columns": [f["name"] for f in meta_d.get("fields", [])], "records_downloaded": len(rows), "records_reported": total,
        "files": {data.name: {"bytes": data.stat().st_size, "sha256": sha256(data)},
                  meta.name: {"bytes": meta.stat().st_size, "sha256": sha256(meta)}},
    }
    write_source(folder, {"shelter": "louisville", **info})
    return {"shelter": "louisville", **info}


def acquire_dallas() -> dict:
    folder = EXT / "dallas_animal_services"; folder.mkdir(parents=True, exist_ok=True)
    base = "https://www.dallasopendata.com/resource/txcn-ne83.json"
    meta_url = "https://www.dallasopendata.com/api/views/txcn-ne83.json"
    meta = folder / "dallas_txcn-ne83_metadata.json"; data = folder / "dallas_animal_services_dogs_cats_fy2019_2026.csv"
    curl(meta_url, meta)
    years = ["FY2019", "FY2020", "FY2021", "FY2022", "FY2023", "FY2024", "FY2025", "FY2026"]
    where = "animal_type in('DOG','CAT') AND year in(" + ",".join(f"'{y}'" for y in years) + ")"
    from urllib.parse import urlencode
    rows = []; offset = 0; limit = 25000
    while True:
        params = {"$select": "*", "$where": where, "$order": ":id", "$limit": limit, "$offset": offset}
        url = base + "?" + urlencode(params)
        tmp = folder / "_page.json"; curl(url, tmp, timeout=240)
        try:
            d = json.loads(tmp.read_text())
        except Exception:
            raise RuntimeError(f"Dallas page parse failed at offset {offset}: {tmp.read_text()[:300]}")
        if not isinstance(d, list) or not d:
            break
        rows.extend(d); offset += len(d)
        print(f"  dallas {offset} rows", flush=True)
        if len(d) < limit:
            break
    if rows:
        keys = sorted({k for r in rows for k in r.keys()})
        with data.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    meta_d = json.loads(meta.read_text())
    info = {
        "name": meta_d.get("name"), "source_page": "https://www.dallasopendata.com/d/txcn-ne83",
        "url_api": base, "license_field": "none stated (City of Dallas Open Data Policy; attribution City of Dallas)",
        "attribution": meta_d.get("attribution"), "date_selection": "fiscal years FY2019–FY2026; dogs and cats",
        "columns": [c["name"] for c in meta_d.get("columns", [])], "records_downloaded": len(rows),
        "files": {data.name: {"bytes": data.stat().st_size, "sha256": sha256(data)},
                  meta.name: {"bytes": meta.stat().st_size, "sha256": sha256(meta)}},
    }
    write_source(folder, {"shelter": "dallas", **info})
    return {"shelter": "dallas", **info}


def main() -> int:
    results = []
    for fn in (acquire_sonoma, acquire_long_beach, acquire_louisville, acquire_dallas):
        print("===", fn.__name__, "===", flush=True)
        t0 = time.time(); info = fn(); info["acquisition_seconds"] = round(time.time() - t0, 1)
        results.append(info); print("  done", info["shelter"], info.get("records_downloaded", ""), round(time.time()-t0,1), "s", flush=True)
    (ROOT / "artifacts" / "public").mkdir(parents=True, exist_ok=True)
    (ROOT / "artifacts" / "public" / "phase6a1_acquisition_run.json").write_text(json.dumps({
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": "Raw data stored under gitignored data/external/; this manifest records sources, licences and checksums.",
        "datasets": results,
    }, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
