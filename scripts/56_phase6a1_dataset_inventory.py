#!/usr/bin/env python3
"""Phase 6A.1 — assemble the dataset inventory JSON (sources, licences, schema, dates, counts, missingness)."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "external"
OUT = ROOT / "artifacts" / "public" / "phase6a1_dataset_inventory.json"
ACQ = ROOT / "artifacts" / "public" / "phase6a1_acquisition_run.json"
AUDIT = ROOT / "artifacts" / "public" / "phase6a1_harmonization_audit.json"
MY = ROOT / "artifacts" / "public" / "phase6a1_malaysian_archive_feasibility.json"

LICENSE_SUMMARY = {
    "austin_animal_center": {"licence": "Public domain (City of Austin open data; licenseId PUBLIC_DOMAIN in Socrata metadata; research/external-data-register.md)", "redistribution": "permitted (public domain)", "local_raw": "data/external/austin_animal_center/", "acquired": "prior Phase 0A"},
    "sonoma_animal_shelter": {"licence": "County of Sonoma Terms of Use (no explicit open licence; license field unset)", "redistribution": "not explicitly granted; use local research only; do not redistribute raw records", "local_raw": "data/external/sonoma_animal_shelter/", "acquired": "2026-12-18"},
    "long_beach_animal_shelter": {"licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/", "redistribution": "permitted with attribution to City of Long Beach Animal Care Services", "local_raw": "data/external/long_beach_animal_shelter/", "acquired": "2026-12-18"},
    "louisville_animal_services": {"licence": "Open Data Commons Public Domain Dedication and License (PDDL) per Louisville terms page", "redistribution": "permitted; no copyright/attribution requirement", "local_raw": "data/external/louisville_animal_services/", "acquired": "2026-12-18"},
    "dallas_animal_services": {"licence": "No licence field; City of Dallas Open Data Policy (data published as public open data; attribution City of Dallas)", "redistribution": "not explicitly licensed for redistribution; use local research only; do not redistribute raw records", "local_raw": "data/external/dallas_animal_services/", "acquired": "2026-12-18"},
}
NOT_ACQUIRED = [
    {"source": "Shelter Animals Count (animal-level data)", "url": "https://www.shelteranimalscount.org/animal-level-data/", "status": "Not acquired", "reason": "Request page states dataset requests are closed for remainder of the year (check 2027); available for a fee for research/non-commercial use under a Data Use Agreement; not open downloadable microdata."},
    {"source": "Shelter Animals Count (public dashboards)", "url": "https://www.shelteranimalscount.org/explore-the-data/", "status": "Not acquired", "reason": "Aggregate dashboards only; not animal-level records."},
    {"source": "Malaysian / Southeast Asian public historical animal-level shelter microdata", "status": "None located", "reason": "No public historical animal-level intake/outcome dataset found for Malaysia, Singapore, Thailand, Indonesia, Vietnam or Philippines in searches of a 635-dataset open-pet-data directory (PawsitivID), national open-data portals and web searches. PawsitivID has no Malaysia/Singapore entries; Thailand/Indonesia/Philippines appear only in a cross-country owned/street/shelter population-estimate dataset (not animal-level outcomes). Existing PetFinder.my Adoption Prediction archive is restricted and listing-level."},
    {"source": "Taiwan Animal Adoption (data.gov.tw dataset 85903)", "status": "Investigated — excluded", "reason": "East Asia, not Southeast Asia; active adoption-listing snapshot (posting/open/close dates), not historical intake/outcome records or competing exits; open government licence but not suitable for multi-shelter care-runway validation."},
    {"source": "PetFinder.my Adoption Prediction archive (local restricted)", "status": "Restricted local only", "reason": "14,993 listing records, ordinal AdoptionSpeed intervals, no dates/competing outcomes; local feasibility analysis only; no redistribution or model weights."},
]


def main() -> int:
    acq = json.loads(ACQ.read_text()) if ACQ.exists() else {"datasets": []}
    audit = json.loads(AUDIT.read_text()) if AUDIT.exists() else {"shelters": []}
    my = json.loads(MY.read_text()) if MY.exists() else {}
    recs = []
    load_by_shelter = audit.get("load_audits", {})
    if not load_by_shelter:
        load_by_shelter = {s.get("shelter"): s.get("load_audits") for s in audit.get("shelters", [])}
    for d in acq.get("datasets", []):
        s = d.get("shelter"); lic = LICENSE_SUMMARY.get(s, {})
        la = load_by_shelter.get(s) or {}
        recs.append({"shelter": s, "name": d.get("name"), "source_page": d.get("source_page"), "licence": lic.get("licence"), "redistribution": lic.get("redistribution"),
                     "columns": d.get("columns"), "raw_rows": la.get("raw_rows") or d.get("records_downloaded"), "dog_cat_rows": la.get("dog_cat_rows") or la.get("raw_rows"),
                     "files": d.get("files"), "local_raw": lic.get("local_raw"), "acquisition_seconds": d.get("acquisition_seconds")})
    # Austin from existing local acquisition
    recs.insert(0, {"shelter": "austin", "name": "Austin Animal Center Intakes and Outcomes (2013-10-01 to 2025-05-05)", "source_page": "https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm", "licence": LICENSE_SUMMARY["austin_animal_center"]["licence"], "redistribution": LICENSE_SUMMARY["austin_animal_center"]["redistribution"], "local_raw": LICENSE_SUMMARY["austin_animal_center"]["local_raw"], "acquired": "prior Phase 0A", "raw_rows": 173812, "dog_cat_rows": 163853, "raw_rows_note": "173,812 intake rows / 173,775 outcome rows (prior acquisition); clean Dog+Cat episodes 163,853 in earlier phase, 138,476 intakes <2023 used here"})
    harm = {s["shelter"]: s for s in audit.get("shelters", [])}
    for r in recs:
        h = harm.get(r["shelter"], {})
        r["harmonized"] = {"episodes": h.get("episodes"), "fit_episodes": h.get("fit"), "eval_episodes": h.get("eval"),
                            "date_min": h.get("date_min"), "date_max": h.get("date_max"), "species": h.get("species"),
                            "events": h.get("events"), "missing_pct": h.get("missing_pct"), "age_bands": h.get("age_bands")}
    out = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "6A.1",
        "note": "Raw datasets are acquired locally under gitignored data/external/; this inventory is aggregate metadata only. No PetFinder.my endpoints were used and no restricted data or weights are published.",
        "acquired_datasets": recs,
        "not_acquired_or_excluded": NOT_ACQUIRED,
        "harmonization": {"common_schema": audit.get("common_schema"), "event_map": audit.get("event_map"), "shelters": audit.get("shelters"), "load_audits": audit.get("load_audits")},
        "malaysian_archive_feasibility": my,
        "protocol_notes": ["Harmonization windows: Austin fit<2020, eval 2021-2022, 2023-2025 excluded; Sonoma fit<2023, eval 2023-2025H1; Long Beach fit<2024, eval 2024-2025; Louisville fit<2025, eval 2025-2026H1; Dallas fit<2024, eval 2024-2025H1 (FY2019-2026 subset).", "Episode filters: Dog/Cat only; valid intake date; missing outcome censored at dataset cutoff; eval requires complete 84-day follow-up."],
    }
    OUT.write_text(json.dumps(out, indent=2, default=str) + "\n")
    print("wrote", OUT, "| acquired", len(recs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
