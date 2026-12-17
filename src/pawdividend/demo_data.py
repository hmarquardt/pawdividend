"""Deterministic synthetic demonstration seed & reset utility (fictional profiles only)."""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

from aifurgood.governance import utc_now_iso
from pawdividend.charity_admin import CharityAdminService
from pawdividend.config import DEMO_IMAGES_DIR
from pawdividend.db import connect_db, init_schema
from pawdividend.intelligence import IntelligenceService
from pawdividend.ledger import AccountingLedger
from pawdividend.payment_adapter import SimulatedPaymentAdapter
from pawdividend.privacy import PrivacyService
from pawdividend.receipts import ReceiptService

FICTIONAL_ANIMALS: list[dict[str, Any]] = [
    {"id": "anm_01", "org": "org_kl_paws", "name": "Bintang (Fictional)", "species": "Dog", "age": 38.0, "mix": True, "ster": True, "state": "Selangor", "img": "pet_01_bintang.png", "bio": "Calm senior-leaning Malaysian kampung mixed-breed recovering from tick fever; gentle leash walker."},
    {"id": "anm_02", "org": "org_kl_paws", "name": "Mochi (Fictional)", "species": "Cat", "age": 2.5, "mix": False, "ster": True, "state": "Kuala Lumpur", "img": "pet_02_mochi.png", "bio": "Playful cream tabby kitten rescued from storm drain; high photo appeal."},
    {"id": "anm_03", "org": "org_penang_ind", "name": "Kopi (Fictional)", "species": "Dog", "age": 48.0, "mix": True, "ster": True, "state": "Penang", "img": "pet_03_kopi.png", "bio": "Four-year-old community dog cared for by verified-charity-overseen foster rescuer."},
    {"id": "anm_04", "org": "org_sabah_shelter", "name": "Kuih (Fictional)", "species": "Cat", "age": 18.0, "mix": True, "ster": True, "state": "Sabah", "img": "pet_04_kuih.png", "bio": "Adult domestic shorthair from regional Sabah shelter requiring dental extraction."},
    {"id": "anm_05", "org": "org_kl_paws", "name": "Durian (Fictional)", "species": "Dog", "age": 60.0, "mix": True, "ster": True, "state": "Selangor", "img": "pet_05_durian.png", "bio": "Five-year-old mixed hound with hip dysplasia therapy needs; frequently skipped on galleries."},
    {"id": "anm_06", "org": "org_kl_paws", "name": "Santan (Fictional)", "species": "Cat", "age": 3.0, "mix": False, "ster": True, "state": "Kuala Lumpur", "img": "pet_06_santan.png", "bio": "White Domestic kitten receiving post-rescue eye drops."},
    {"id": "anm_07", "org": "org_penang_ind", "name": "Ciku (Fictional)", "species": "Dog", "age": 28.0, "mix": True, "ster": True, "state": "Penang", "img": "pet_07_ciku.png", "bio": "Adult roadside accident survivor needing orthopedic plate follow-up."},
    {"id": "anm_08", "org": "org_sabah_shelter", "name": "Laksa (Fictional)", "species": "Cat", "age": 42.0, "mix": True, "ster": True, "state": "Sabah", "img": "pet_08_laksa.png", "bio": "Black-coat adult shorthair often overlooked in online photo streams."},
    {"id": "anm_09", "org": "org_kl_paws", "name": "Teko (Fictional)", "species": "Dog", "age": 88.0, "mix": True, "ster": True, "state": "Selangor", "img": "pet_09_teko.png", "bio": "Senior seven-year-old camp dog with benign tumor removal sutures."},
    {"id": "anm_10", "org": "org_kl_paws", "name": "Pandan (Fictional)", "species": "Cat", "age": 16.0, "mix": True, "ster": True, "state": "Kuala Lumpur", "img": "pet_10_pandan.png", "bio": "Shy mackerel tabby recovering smoothly in foster care."},
    {"id": "anm_11", "org": "org_sabah_shelter", "name": "Milo (Fictional)", "species": "Dog", "age": 10.0, "mix": True, "ster": True, "state": "Sabah", "img": "pet_11_milo.png", "bio": "Adolescent kampung pup undergoing parvovirus supportive hydration."},
    {"id": "anm_12", "org": "org_us_austin_demo", "name": "Kaya (Fictional)", "species": "Cat", "age": 54.0, "mix": True, "ster": True, "state": "Texas", "img": "pet_12_kaya.png", "bio": "US partner demo adult ginger tabby with chronic stomatitis dental care."},
    {"id": "anm_13", "org": "org_penang_ind", "name": "Serai (Fictional)", "species": "Dog", "age": 30.0, "mix": True, "ster": True, "state": "Penang", "img": "pet_13_serai.png", "bio": "Three-legged mixed terrier adapting quickly post-amputation."},
    {"id": "anm_14", "org": "org_kl_paws", "name": "Halia (Fictional)", "species": "Cat", "age": 6.0, "mix": False, "ster": True, "state": "Selangor", "img": "pet_14_halia.png", "bio": "Energetic young ginger cat awaiting spay recovery clearance."},
    {"id": "anm_15", "org": "org_kl_paws", "name": "Roti (Fictional)", "species": "Dog", "age": 22.0, "mix": True, "ster": True, "state": "Kuala Lumpur", "img": "pet_15_rotiboy.png", "bio": "Shy adult dog showing strong improvement with quiet foster routine."},
    {"id": "anm_16", "org": "org_sabah_shelter", "name": "Kelapa (Fictional)", "species": "Cat", "age": 34.0, "mix": True, "ster": True, "state": "Sabah", "img": "pet_16_kelapa.png", "bio": "Adult blue-grey shorthair treated for fungal skin infection."},
    # Two intentional fallback cases (missing photo & missing age/species attributes)
    {"id": "anm_17", "org": "org_kl_paws", "name": "Asam (No-Photo Fallback)", "species": "Dog", "age": 45.0, "mix": True, "ster": True, "state": "Selangor", "img": None, "bio": "Newly admitted rural dog awaiting portrait photography; triggers zero-photo rules fallback."},
    {"id": "anm_18", "org": "org_unverified_rescue", "name": "Sambal (Unverified Org Demo)", "species": None, "age": None, "mix": None, "ster": False, "state": "Johor", "img": None, "bio": "Profile intentionally belonging to an unverified org and missing age/photo to demonstrate eligibility blocking & wide uncertainty."},
]

FICTIONAL_NEEDS: list[dict[str, Any]] = [
    {"id": "need_01", "animal": "anm_01", "org": "org_kl_paws", "scope": "animal_specific", "cat": "medical_treatment", "title": "Tick-fever blood panel & doxycycline protocol", "target": 32_000, "urg": "high", "doc": True, "approved": True},
    {"id": "need_02", "animal": "anm_02", "org": "org_kl_paws", "scope": "animal_specific", "cat": "vaccination_preventive", "title": "Kitten core vaccine booster", "target": 12_000, "urg": "routine", "doc": True, "approved": True},
    {"id": "need_03", "animal": "anm_03", "org": "org_penang_ind", "scope": "animal_specific", "cat": "emergency_surgery", "title": "Hind-limb fracture stabilization surgery", "target": 85_000, "urg": "critical", "doc": True, "approved": True},
    {"id": "need_04", "animal": "anm_04", "org": "org_sabah_shelter", "scope": "animal_specific", "cat": "medical_treatment", "title": "Full-mouth dental scaling & 4 extractions", "target": 44_000, "urg": "high", "doc": True, "approved": True},
    {"id": "need_05", "animal": "anm_05", "org": "org_kl_paws", "scope": "animal_specific", "cat": "rehabilitation", "title": "6-week joint hydrotherapy & pain management", "target": 52_000, "urg": "high", "doc": True, "approved": True},
    {"id": "need_06", "animal": "anm_06", "org": "org_kl_paws", "scope": "animal_specific", "cat": "medical_treatment", "title": "Ophthalmic antibiotic & ulcer recheck", "target": 18_000, "urg": "medium", "doc": True, "approved": True},
    {"id": "need_07", "animal": "anm_07", "org": "org_penang_ind", "scope": "animal_specific", "cat": "rehabilitation", "title": "Post-orthopedic bandage & X-ray series", "target": 36_000, "urg": "high", "doc": True, "approved": True},
    {"id": "need_08", "animal": "anm_08", "org": "org_sabah_shelter", "scope": "animal_specific", "cat": "nutrition_shelter", "title": "Renal-support wet diet (90-day supply)", "target": 24_000, "urg": "medium", "doc": True, "approved": True},
    {"id": "need_09", "animal": "anm_09", "org": "org_kl_paws", "scope": "animal_specific", "cat": "emergency_surgery", "title": "Senior mass excision & histopathology", "target": 68_000, "urg": "critical", "doc": True, "approved": True},
    {"id": "need_10", "animal": "anm_10", "org": "org_kl_paws", "scope": "animal_specific", "cat": "vaccination_preventive", "title": "Annual vaccine & flea/tick spot-on", "target": 14_000, "urg": "routine", "doc": True, "approved": True},
    {"id": "need_11", "animal": "anm_11", "org": "org_sabah_shelter", "scope": "animal_specific", "cat": "emergency_surgery", "title": "Hospital IV fluid therapy & isolation ward", "target": 74_000, "urg": "critical", "doc": True, "approved": True},
    {"id": "need_12", "animal": "anm_12", "org": "org_us_austin_demo", "scope": "animal_specific", "cat": "medical_treatment", "title": "US Demo Cat stomatitis biopsy & care", "target": 38_000, "urg": "high", "doc": True, "approved": True},
    {"id": "need_13", "animal": "anm_13", "org": "org_penang_ind", "scope": "animal_specific", "cat": "rehabilitation", "title": "Mobility harness & suture checkup", "target": 28_000, "urg": "medium", "doc": True, "approved": True},
    {"id": "need_14", "animal": "anm_14", "org": "org_kl_paws", "scope": "animal_specific", "cat": "vaccination_preventive", "title": "Core FVRCP immunization", "target": 11_000, "urg": "routine", "doc": True, "approved": True},
    {"id": "need_15", "animal": "anm_15", "org": "org_kl_paws", "scope": "animal_specific", "cat": "nutrition_shelter", "title": "Sensitive-stomach prescription kibble", "target": 22_000, "urg": "medium", "doc": True, "approved": True},
    {"id": "need_16", "animal": "anm_16", "org": "org_sabah_shelter", "scope": "animal_specific", "cat": "medical_treatment", "title": "Dermatology medicated baths & culture", "target": 29_000, "urg": "medium", "doc": True, "approved": True},
    {"id": "need_17", "animal": "anm_17", "org": "org_kl_paws", "scope": "animal_specific", "cat": "medical_treatment", "title": "Intake deworming & blood count (No-Photo Demo)", "target": 19_000, "urg": "medium", "doc": True, "approved": True},
    {"id": "need_18", "animal": None, "org": "org_kl_paws", "scope": "shared_shelter", "cat": "shared_facility", "title": "Shared Quarantine Wing Disinfection Supplies", "target": 45_000, "urg": "high", "doc": True, "approved": True},
    {"id": "need_19", "animal": None, "org": "org_sabah_shelter", "scope": "shared_shelter", "cat": "shared_facility", "title": "Shared Kennels Drainage & Cooling Fan", "target": 60_000, "urg": "high", "doc": True, "approved": True},
    # Needs intentionally awaiting operator review / unverified entity (blocked from match/reversion!)
    {"id": "need_20", "animal": "anm_18", "org": "org_unverified_rescue", "scope": "animal_specific", "cat": "medical_treatment", "title": "Unverified Org Intake Exam (Eligibility Blocked Demo)", "target": 25_000, "urg": "high", "doc": False, "approved": False},
    {"id": "need_21", "animal": "anm_01", "org": "org_kl_paws", "scope": "animal_specific", "cat": "nutrition_shelter", "title": "Pending Review Supplemental Treats", "target": 15_000, "urg": "routine", "doc": True, "approved": False},
]


def reset_demo_database(
    db_path: Path,
    intelligence: IntelligenceService | None = None,
    privacy: PrivacyService | None = None,
) -> dict[str, Any]:
    """Deterministically recreate a clean, reproducible synthetic Phase 1 demo DB."""
    if db_path.exists():
        db_path.unlink()
    for suffix in ("-wal", "-shm"):
        p = Path(str(db_path) + suffix)
        if p.exists():
            p.unlink()

    conn = connect_db(db_path)
    init_schema(conn)
    lock = threading.Lock()
    privacy = privacy or PrivacyService()
    intel = intelligence or IntelligenceService()
    admin = CharityAdminService(conn, lock)
    receipts = ReceiptService(conn, lock)
    payment = SimulatedPaymentAdapter(mode="sandbox")
    ledger = AccountingLedger(conn, lock, payment, receipts)

    now = utc_now_iso()
    users = [
        ("usr_donor_1", "fictional_donor_amira", "Amira H. (Simulated Donor)", "donor", "MY", "contact_ref:donor_amira"),
        ("usr_donor_2", "fictional_donor_lim", "Wei Ming L. (Simulated Donor)", "donor", "MY", "contact_ref:donor_lim"),
        ("usr_donor_us", "fictional_donor_sam", "Sam R. (Simulated US Donor)", "donor", "US", "contact_ref:donor_sam"),
        ("usr_rescuer_1", "fictional_rescuer_siti", "Dr. Siti Care Ops (Simulated Rescuer)", "rescuer", "MY", "contact_ref:rescuer_siti"),
        ("usr_sponsor_1", "fictional_sponsor_kancil", "Kancil Pet Co. CSR (Simulated Sponsor)", "sponsor", "MY", "contact_ref:sponsor_kancil"),
        ("usr_operator_1", "fictional_operator_nora", "Nora Compliance Officer (Charity Operator)", "charity_operator", "MY", "contact_ref:operator_nora"),
    ]
    for uid, handle, dname, role, jur, contact in users:
        conn.execute(
            """
            INSERT INTO users (id, handle, display_name, role, jurisdiction, encrypted_contact, erased_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, NULL, ?)
            """,
            (uid, handle, dname, role, jur, privacy.encrypt_metadata(contact), now),
        )
    conn.execute(
        "UPDATE users SET organization_ids_json = ? WHERE id = 'usr_rescuer_1'",
        (json.dumps(["org_kl_paws", "org_penang_ind"]),),
    )
    conn.commit()

    op_row = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_operator_1'").fetchone())
    sp_row = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_sponsor_1'").fetchone())
    donor1 = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
    donor2 = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_donor_2'").fetchone())
    donor_us = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_donor_us'").fetchone())

    # 1. Organizations (verified charities, charity-administered independent rescuer, unverified entity)
    admin.create_organization(
        org_id="org_kl_paws",
        legal_name="Pertubuhan Kebajikan Haiwan Lembah Demo (Fictional Bhd)",
        entity_type="registered_charity",
        jurisdiction="MY",
        currency="MYR",
        registration_type="SSM_CLBG",
        registration_number="SIM-CLBG-2024001",
        tax_status="Non-Deductible Registered CLBG (s44(6) Pending Demo)",
        state_region="Selangor",
        supporting_evidence_note="Simulated CLBG constitution verified locally.",
        authorized_representatives=["Nora Compliance Officer", "Dr. Siti Care Ops"],
    )
    admin.verify_organization(
        org_id="org_kl_paws",
        operator_user=op_row,
        status="verified",
        evidence_note="Phase 1 fictional verification complete (official tax receipts locked).",
    )

    admin.create_organization(
        org_id="org_sabah_shelter",
        legal_name="Persatuan Lindungan Haiwan Borneo Demo (Fictional)",
        entity_type="registered_charity",
        jurisdiction="MY",
        currency="MYR",
        registration_type="ROS_SOCIETY",
        registration_number="SIM-PPM-0088-SBH",
        tax_status="ROS Society (Non-s44(6) Simulated)",
        state_region="Sabah",
        supporting_evidence_note="Fictional ROS certificate inspected.",
        authorized_representatives=["Sabah Foster Lead"],
    )
    admin.verify_organization(
        org_id="org_sabah_shelter",
        operator_user=op_row,
        status="verified",
        evidence_note="Verified regional society demo record.",
    )

    admin.create_organization(
        org_id="org_penang_ind",
        legal_name="Penang Street Paws Foster Collective (Fictional Independent Rescuer)",
        entity_type="independent_rescuer",
        jurisdiction="MY",
        currency="MYR",
        registration_type="INDIVIDUAL_FOSTER_MOA",
        registration_number="SIM-MOA-PNG-012",
        tax_status="Charity-Administered Non-Charity Rescuer",
        state_region="Penang",
        supporting_evidence_note="Fiscal oversight agreement linked to org_kl_paws.",
        administering_charity_id="org_kl_paws",
        authorized_representatives=["Penang Foster Coord"],
    )
    admin.verify_organization(
        org_id="org_penang_ind",
        operator_user=op_row,
        status="verified",
        evidence_note="Verified under administering charity org_kl_paws.",
    )

    admin.create_organization(
        org_id="org_us_austin_demo",
        legal_name="Central Texas Fictional Rescue League Inc.",
        entity_type="registered_charity",
        jurisdiction="US",
        currency="USD",
        registration_type="IRS_501C3_DEMO",
        registration_number="SIM-EIN-00-0000123",
        tax_status="Simulated 501(c)(3) Reference (Official Receipts Locked)",
        state_region="Texas",
        supporting_evidence_note="Simulated US nonprofit determination letter.",
        authorized_representatives=["Texas Demo Director"],
    )
    admin.verify_organization(
        org_id="org_us_austin_demo",
        operator_user=op_row,
        status="verified",
        evidence_note="Verified US partner charity template demo.",
    )

    admin.create_organization(
        org_id="org_unverified_rescue",
        legal_name="Johor Unverified Demo Rescue",
        entity_type="registered_charity",
        jurisdiction="MY",
        currency="MYR",
        registration_type="ROS_PENDING",
        registration_number="SIM-PENDING-999",
        tax_status="Unverified Default Status",
        state_region="Johor",
        supporting_evidence_note="Awaiting verification evidence.",
    )

    # 2. Seed Fictional Animals + Real Intelligence Outputs
    animal_intel_cache: dict[str, dict[str, Any]] = {}
    for a in FICTIONAL_ANIMALS:
        img_path = DEMO_IMAGES_DIR / a["img"] if a["img"] else None
        intel_res = intel.score_profile_and_need(
            species=a["species"],
            age_months=a["age"],
            is_mixed_breed=a["mix"],
            is_stray_intake=True,
            image_path=img_path,
            expense_category="medical_treatment",
            target_cents=30_000,
            urgency_tier="medium",
            has_supporting_doc=True,
            sterilized_or_vaccinated=a["ster"],
        )
        animal_intel_cache[a["id"]] = intel_res
        conn.execute(
            """
            INSERT INTO animals (
                id, organization_id, fictional_name, species, age_months,
                is_mixed_breed, is_stray_intake, sterilized_or_vaccinated,
                state_region, bio_summary, image_filename, intelligence_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
            """,
            (
                a["id"],
                a["org"],
                a["name"],
                a["species"],
                a["age"],
                None if a["mix"] is None else (1 if a["mix"] else 0),
                1 if a["ster"] else 0,
                a["state"],
                a["bio"],
                a["img"],
                json.dumps(intel_res, sort_keys=True),
                now,
            ),
        )
    conn.commit()

    # 3. Seed Itemized Needs
    for n in FICTIONAL_NEEDS:
        welfare = intel.evaluate_documented_welfare_need(
            expense_category=n["cat"],
            target_cents=n["target"],
            urgency_tier=n["urg"],
            has_supporting_doc=n["doc"],
            sterilized_or_vaccinated=True,
        )
        conn.execute(
            """
            INSERT INTO funding_needs (
                id, animal_id, organization_id, need_scope, category, title, currency,
                target_cents, funded_cents, urgency_tier, has_supporting_doc,
                supporting_doc_ref, welfare_need_score, eligibility_status,
                reviewed_by, reviewed_at, completion_status, completion_note, completed_at, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, 'pending_review', NULL, NULL, 'open', '', NULL, ?)
            """,
            (
                n["id"],
                n["animal"],
                n["org"],
                n["scope"],
                n["cat"],
                n["title"],
                "USD" if n["org"] == "org_us_austin_demo" else "MYR",
                n["target"],
                n["urg"],
                1 if n["doc"] else 0,
                f"SIM-INV-{n['id'].upper()}.pdf" if n["doc"] else "",
                welfare["documented_welfare_need_score"],
                now,
            ),
        )
    conn.commit()
    for n in FICTIONAL_NEEDS:
        if n["approved"]:
            admin.review_funding_need(
                need_id=n["id"],
                operator_user=op_row,
                decision="approved",
                note="Simulated intake quote checked against veterinary schedule.",
            )

    # 4. Seed 3 Representative Campaigns + Lifecycle Events
    cmp1 = ledger.create_campaign(
        campaign_id="cmp_malaysia_overlooked",
        sponsor_user=sp_row,
        sponsor_org_name="Kancil Pet Nutrition CSR (Fictional)",
        title="Overlooked Senior & Regional Medical Fund (MYR Capped 1:1 + Reversion)",
        currency="MYR",
        jurisdiction_scope="MY",
        eligible_states=["Selangor", "Kuala Lumpur", "Penang", "Sabah"],
        eligible_categories=["ALL"],
        max_match_per_contrib_cents=10_000,
        committed_budget_cents=120_000,  # RM 1,200.00
        admin_allowance_cents=6_000,  # Separate RM 60.00 admin subsidy
        auto_reversion_consent=True,
        settle_immediately=True,
        duration_days=30,
    )
    cmp2 = ledger.create_campaign(
        campaign_id="cmp_us_demo_no_reversion",
        sponsor_user=sp_row,
        sponsor_org_name="Lone Star Fictional Pet Grants",
        title="US Partner Preventive & Stomatitis Demo (No Auto-Reversion Consent)",
        currency="USD",
        jurisdiction_scope="US",
        eligible_states=["Texas"],
        eligible_categories=["ALL"],
        max_match_per_contrib_cents=15_000,
        committed_budget_cents=40_000,
        admin_allowance_cents=0,
        auto_reversion_consent=False,
        settle_immediately=True,
        duration_days=14,
    )
    cmp3 = ledger.create_campaign(
        campaign_id="cmp_past_settled_demo",
        sponsor_user=sp_row,
        sponsor_org_name="Harbor Fictional Foundation",
        title="Nov-Dec Closed Sabah/Penang Reversion Settlement Demo",
        currency="MYR",
        jurisdiction_scope="MY",
        eligible_states=["Sabah", "Penang"],
        eligible_categories=["emergency_surgery", "rehabilitation", "medical_treatment"],
        max_match_per_contrib_cents=10_000,
        committed_budget_cents=65_000,
        admin_allowance_cents=3_250,
        auto_reversion_consent=True,
        settle_immediately=True,
        duration_days=21,
    )

    # Seed realistic donor contributions across cmp1, cmp2, cmp3 + refund & fail states
    ledger.process_contribution(
        donor_user=donor1,
        campaign_id=cmp1["id"],
        currency=cmp1["currency"],
        need_id="need_01",
        donor_amount_cents=8_000,
        idempotency_key="demo-seed-c1",
    )
    c2 = ledger.process_contribution(
        donor_user=donor2,
        campaign_id=cmp1["id"],
        currency=cmp1["currency"],
        need_id="need_05",
        donor_amount_cents=6_000,
        idempotency_key="demo-seed-c2",
    )
    ledger.process_contribution(
        donor_user=donor1,
        campaign_id=cmp1["id"],
        currency=cmp1["currency"],
        need_id="need_09",
        donor_amount_cents=12_000,  # Triggers per-contribution RM 100 cap (matched 10,000!)
        idempotency_key="demo-seed-c3",
    )
    # Refunded seed contribution (audit-visible!)
    ledger.refund_or_reverse_contribution(
        contribution_id=c2["contribution"]["id"],
        operator_user=op_row,
        kind="refund",
        reason="Demo seed simulated duplicate card chargeback refund",
    )
    # Failed simulated payment (zero cash, zero receipt)
    ledger.process_contribution(
        donor_user=donor2,
        campaign_id=cmp1["id"],
        currency=cmp1["currency"],
        need_id="need_04",
        donor_amount_cents=5_000,
        idempotency_key="demo-seed-c4-fail",
        payment_outcome="failed",
    )
    # US demo contribution
    ledger.process_contribution(
        donor_user=donor_us,
        campaign_id=cmp2["id"],
        currency=cmp2["currency"],
        need_id="need_12",
        donor_amount_cents=10_000,
        idempotency_key="demo-seed-c5-us",
    )
    # Past campaign partial match + expiration automatic reversion settlement
    ledger.process_contribution(
        donor_user=donor1,
        campaign_id=cmp3["id"],
        currency=cmp3["currency"],
        need_id="need_03",
        donor_amount_cents=10_000,
        idempotency_key="demo-seed-c6-cmp3",
    )
    settlement = ledger.expire_and_settle_campaign(
        campaign_id=cmp3["id"],
        operator_user=op_row,
        grant_authorized=True,
        early_close_reason="Seeded closed campaign for the fictional walkthrough.",
    )
    reconcile_summary = ledger.reconcile()
    conn.close()

    return {
        "status": "reset_complete",
        "animals_seeded": len(FICTIONAL_ANIMALS),
        "needs_seeded": len(FICTIONAL_NEEDS),
        "campaigns_seeded": 3,
        "expired_campaign_reversion_cents": settlement["campaign"]["reverted_grant_cents"],
        "reconcile_zero_overspend": reconcile_summary["invariant_zero_overspend"],
    }
