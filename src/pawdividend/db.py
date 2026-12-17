"""SQLite WAL relational schema & connection helper for PawDividend currency-safe sandbox."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    handle TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('donor', 'rescuer', 'sponsor', 'charity_operator')),
    jurisdiction TEXT NOT NULL CHECK (jurisdiction IN ('MY', 'US')),
    organization_ids_json TEXT NOT NULL DEFAULT '[]',
    encrypted_contact TEXT NOT NULL DEFAULT '',
    erased_at TEXT DEFAULT NULL,
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY,
    legal_name TEXT NOT NULL,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('registered_charity', 'independent_rescuer')),
    jurisdiction TEXT NOT NULL CHECK (jurisdiction IN ('MY', 'US')),
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    registration_type TEXT NOT NULL,
    registration_number TEXT NOT NULL,
    tax_status TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (verification_status IN ('unverified', 'verified', 'suspended')),
    verified_by_operator_id TEXT DEFAULT NULL,
    verified_at TEXT DEFAULT NULL,
    supporting_evidence_note TEXT NOT NULL DEFAULT '',
    administering_charity_id TEXT DEFAULT NULL REFERENCES organizations(id),
    authorized_representatives_json TEXT NOT NULL DEFAULT '[]',
    official_tax_receipts_enabled INTEGER NOT NULL DEFAULT 0 CHECK (official_tax_receipts_enabled = 0),
    retention_days INTEGER NOT NULL DEFAULT 2555 CHECK (retention_days >= 365),
    state_region TEXT NOT NULL,
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS animals (
    id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    created_by_user_id TEXT DEFAULT NULL REFERENCES users(id),
    fictional_name TEXT NOT NULL,
    species TEXT,
    age_months REAL,
    is_mixed_breed INTEGER,
    is_stray_intake INTEGER DEFAULT NULL,
    sterilized_or_vaccinated INTEGER NOT NULL DEFAULT 1,
    state_region TEXT NOT NULL,
    bio_summary TEXT NOT NULL,
    image_filename TEXT,
    intelligence_json TEXT NOT NULL,
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS funding_needs (
    id TEXT PRIMARY KEY,
    animal_id TEXT REFERENCES animals(id),
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    created_by_user_id TEXT DEFAULT NULL REFERENCES users(id),
    need_scope TEXT NOT NULL CHECK (need_scope IN ('animal_specific', 'shared_shelter')),
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    target_cents INTEGER NOT NULL CHECK (target_cents > 0),
    funded_cents INTEGER NOT NULL DEFAULT 0 CHECK (funded_cents >= 0),
    urgency_tier TEXT NOT NULL CHECK (urgency_tier IN ('critical', 'high', 'medium', 'routine')),
    has_supporting_doc INTEGER NOT NULL DEFAULT 0 CHECK (has_supporting_doc IN (0, 1)),
    supporting_doc_ref TEXT NOT NULL DEFAULT '',
    welfare_need_score REAL NOT NULL,
    eligibility_status TEXT NOT NULL DEFAULT 'pending_review' CHECK (eligibility_status IN ('pending_review', 'approved', 'rejected')),
    reviewed_by TEXT DEFAULT NULL,
    reviewed_at TEXT DEFAULT NULL,
    completion_status TEXT NOT NULL DEFAULT 'open' CHECK (completion_status IN ('open', 'fulfilled', 'verified_completed')),
    completion_note TEXT NOT NULL DEFAULT '',
    completed_at TEXT DEFAULT NULL,
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS campaigns (
    id TEXT PRIMARY KEY,
    sponsor_user_id TEXT NOT NULL REFERENCES users(id),
    sponsor_org_name TEXT NOT NULL,
    title TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    jurisdiction_scope TEXT NOT NULL CHECK (jurisdiction_scope IN ('MY', 'US', 'BOTH')),
    eligible_states_json TEXT NOT NULL,
    eligible_categories_json TEXT NOT NULL,
    match_ratio_num INTEGER NOT NULL DEFAULT 1 CHECK (match_ratio_num = 1),
    match_ratio_den INTEGER NOT NULL DEFAULT 1 CHECK (match_ratio_den = 1),
    max_match_per_contrib_cents INTEGER NOT NULL CHECK (max_match_per_contrib_cents > 0),
    committed_budget_cents INTEGER NOT NULL CHECK (committed_budget_cents > 0),
    settled_budget_cents INTEGER NOT NULL DEFAULT 0 CHECK (settled_budget_cents >= 0),
    reserved_match_cents INTEGER NOT NULL DEFAULT 0 CHECK (reserved_match_cents >= 0),
    matched_cents INTEGER NOT NULL DEFAULT 0 CHECK (matched_cents >= 0),
    reverted_grant_cents INTEGER NOT NULL DEFAULT 0 CHECK (reverted_grant_cents >= 0),
    unallocated_retained_cents INTEGER NOT NULL DEFAULT 0 CHECK (unallocated_retained_cents >= 0),
    returned_to_sponsor_cents INTEGER NOT NULL DEFAULT 0 CHECK (returned_to_sponsor_cents >= 0),
    post_close_pending_cents INTEGER NOT NULL DEFAULT 0 CHECK (post_close_pending_cents >= 0),
    suspended_pending_cents INTEGER NOT NULL DEFAULT 0 CHECK (suspended_pending_cents >= 0),
    admin_allowance_cents INTEGER NOT NULL DEFAULT 0 CHECK (admin_allowance_cents >= 0),
    auto_reversion_consent INTEGER NOT NULL DEFAULT 0 CHECK (auto_reversion_consent IN (0, 1)),
    consent_recorded_at TEXT DEFAULT NULL,
    early_closed INTEGER NOT NULL DEFAULT 0 CHECK (early_closed IN (0, 1)),
    early_close_reason TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK (status IN (
        'draft_committed',
        'active',
        'expired_pending_authorization',
        'expired_suspended_pending',
        'expired_settled',
        'closed_with_post_close_adjustment',
        'closed'
    )),
    starts_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    settled_by_operator_id TEXT DEFAULT NULL,
    settled_at TEXT DEFAULT NULL,
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS contributions (
    id TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL,
    actor_user_id TEXT NOT NULL REFERENCES users(id),
    request_hash TEXT NOT NULL,
    campaign_id TEXT NOT NULL REFERENCES campaigns(id),
    need_id TEXT NOT NULL REFERENCES funding_needs(id),
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    resolved_administering_charity_id TEXT NOT NULL REFERENCES organizations(id),
    donor_user_id TEXT NOT NULL REFERENCES users(id),
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    donor_amount_cents INTEGER NOT NULL CHECK (donor_amount_cents > 0),
    matched_cents INTEGER NOT NULL DEFAULT 0 CHECK (matched_cents >= 0),
    payment_state TEXT NOT NULL CHECK (payment_state IN ('authorized_payment', 'settled_payment', 'failed', 'canceled', 'refunded', 'reversed')),
    gateway_ref TEXT NOT NULL,
    designated_need_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    settled_at TEXT DEFAULT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(actor_user_id, idempotency_key)
) STRICT;

CREATE TABLE IF NOT EXISTS match_reservations (
    id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL REFERENCES campaigns(id),
    need_id TEXT NOT NULL REFERENCES funding_needs(id),
    contribution_id TEXT DEFAULT NULL REFERENCES contributions(id),
    actor_user_id TEXT NOT NULL REFERENCES users(id),
    organization_id TEXT NOT NULL REFERENCES organizations(id),
    resolved_administering_charity_id TEXT NOT NULL REFERENCES organizations(id),
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    status TEXT NOT NULL CHECK (status IN ('active', 'committed', 'released', 'expired')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS ledger_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tx_ref TEXT NOT NULL,
    bucket TEXT NOT NULL CHECK (bucket IN ('charitable_restricted', 'sponsor_match_pool', 'platform_operating')),
    entry_type TEXT NOT NULL CHECK (entry_type IN (
        'commitment',
        'authorized_payment',
        'settled_payment',
        'reservation',
        'reservation_release',
        'allocation',
        'disbursement',
        'refund',
        'reversal',
        'reversion_grant',
        'unallocated_retained',
        'sponsor_return',
        'post_close_adjustment',
        'suspended_hold',
        'failed',
        'canceled',
        'operating_allowance'
    )),
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    campaign_id TEXT REFERENCES campaigns(id),
    need_id TEXT REFERENCES funding_needs(id),
    contribution_id TEXT REFERENCES contributions(id),
    organization_id TEXT REFERENCES organizations(id),
    administering_charity_id TEXT REFERENCES organizations(id),
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    direction TEXT NOT NULL CHECK (direction IN ('credit', 'debit', 'memo')),
    note TEXT NOT NULL,
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS receipts (
    id TEXT PRIMARY KEY,
    receipt_type TEXT NOT NULL CHECK (receipt_type IN ('donor_acknowledgment', 'sponsor_statement', 'sponsor_adjustment', 'correction_notice')),
    supersedes_receipt_id TEXT DEFAULT NULL REFERENCES receipts(id),
    jurisdiction TEXT NOT NULL CHECK (jurisdiction IN ('MY', 'US')),
    user_id TEXT NOT NULL REFERENCES users(id),
    organization_id TEXT REFERENCES organizations(id),
    campaign_id TEXT REFERENCES campaigns(id),
    contribution_id TEXT REFERENCES contributions(id),
    tax_year INTEGER NOT NULL,
    donor_gift_cents INTEGER NOT NULL DEFAULT 0,
    sponsor_match_info_cents INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL CHECK (currency IN ('MYR', 'USD')),
    tax_deductible INTEGER NOT NULL DEFAULT 0 CHECK (tax_deductible = 0),
    official_tax_receipt INTEGER NOT NULL DEFAULT 0 CHECK (official_tax_receipt = 0),
    watermark TEXT NOT NULL,
    template_payload_json TEXT NOT NULL,
    issued_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_user_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    details_json TEXT NOT NULL,
    created_at TEXT NOT NULL
) STRICT;
"""


def connect_db(db_path: Path) -> sqlite3.Connection:
    """Open an isolated WAL-mode SQLite connection with foreign keys enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create all normalized sandbox tables idempotently."""
    quotas = {
        "organizations": 40, "animals": 100, "funding_needs": 120, "campaigns": 60,
        "contributions": 300, "match_reservations": 300, "ledger_entries": 2500,
        "receipts": 700, "audit_log": 1800,
    }
    conn.executescript(SCHEMA_SQL)
    for table, quota in quotas.items():
        conn.execute(f"""
            CREATE TRIGGER IF NOT EXISTS cap_{table} BEFORE INSERT ON {table}
            WHEN (SELECT count(*) FROM {table}) >= {quota}
            BEGIN SELECT RAISE(ABORT, 'workspace quota'); END;
        """)
    conn.commit()
