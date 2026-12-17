"""Charity administration service: organization verification, need eligibility, and rescuer safeguards."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from typing import Any

from aifurgood.governance import utc_now_iso
from pawdividend.config import DEFAULT_RETENTION_DAYS, JURISDICTION_DEFAULT_CURRENCY, LIVE_FUNDRAISING_ENABLED, validate_currency
from pawdividend.eligibility import need_route
from pawdividend.privacy import PrivacyService


class OrganizationComplianceError(ValueError):
    """Raised when an organization record violates legal/charity representation rules."""


class CharityAdminService:
    """Manages legal entity verification, independent rescuer oversight, and human review gates."""

    def __init__(self, conn: sqlite3.Connection, lock: threading.Lock) -> None:
        self._conn = conn
        self._lock = lock

    def _log_audit(
        self,
        cur: sqlite3.Cursor,
        actor_user_id: str,
        actor_role: str,
        action: str,
        target_type: str,
        target_id: str,
        details: dict[str, Any],
    ) -> None:
        cur.execute(
            """
            INSERT INTO audit_log (actor_user_id, actor_role, action, target_type, target_id, details_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                actor_user_id,
                actor_role,
                action,
                target_type,
                target_id,
                json.dumps(details, sort_keys=True),
                utc_now_iso(),
            ),
        )

    def create_organization(
        self,
        *,
        org_id: str | None = None,
        legal_name: str,
        entity_type: str,
        jurisdiction: str,
        currency: str,
        registration_type: str,
        registration_number: str,
        tax_status: str,
        state_region: str,
        supporting_evidence_note: str = "",
        administering_charity_id: str | None = None,
        authorized_representatives: list[str] | None = None,
        retention_days: int = DEFAULT_RETENTION_DAYS,
    ) -> dict[str, Any]:
        """Register an organization; eligibility and tax deductibility STRICTLY default unverified."""
        PrivacyService.validate_no_prohibited_pii(
            {
                "legal_name": legal_name,
                "registration_number": registration_number,
                "supporting_evidence_note": supporting_evidence_note,
            }
        )
        currency = validate_currency(currency)
        if JURISDICTION_DEFAULT_CURRENCY.get(jurisdiction) != currency:
            raise OrganizationComplianceError("Currency must match the fixture organization's jurisdiction.")
        if entity_type not in {"registered_charity", "independent_rescuer"}:
            raise OrganizationComplianceError(f"Unsupported entity_type: {entity_type}")
        if entity_type == "independent_rescuer":
            if "501(c)(3)" in tax_status or "44(6) Approved" in tax_status:
                raise OrganizationComplianceError(
                    "Independent rescuers MUST NOT be represented as qualified tax-exempt charities."
                )
            if not administering_charity_id:
                raise OrganizationComplianceError(
                    "Independent rescuers must designate an approved administering charitable organization."
                )
        oid = org_id or f"org_{uuid.uuid4().hex[:8]}"
        now = utc_now_iso()
        with self._lock, self._conn:
            cur = self._conn.cursor()
            if administering_charity_id:
                parent = cur.execute(
                    "SELECT id, entity_type, verification_status, jurisdiction, currency FROM organizations WHERE id = ?",
                    (administering_charity_id,),
                ).fetchone()
                if (parent is None or parent["entity_type"] != "registered_charity"
                    or parent["jurisdiction"] != jurisdiction or parent["currency"] != currency):
                    raise OrganizationComplianceError(
                        "Administering charity must be an existing registered_charity organization."
                    )
            cur.execute(
                """
                INSERT INTO organizations (
                    id, legal_name, entity_type, jurisdiction, currency, registration_type,
                    registration_number, tax_status, verification_status,
                    verified_by_operator_id, verified_at, supporting_evidence_note,
                    administering_charity_id, authorized_representatives_json,
                    official_tax_receipts_enabled, retention_days, state_region, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'unverified', NULL, NULL, ?, ?, ?, 0, ?, ?, ?)
                """,
                (
                    oid,
                    legal_name,
                    entity_type,
                    jurisdiction,
                    currency,
                    registration_type,
                    registration_number,
                    tax_status,
                    supporting_evidence_note,
                    administering_charity_id,
                    json.dumps(authorized_representatives or []),
                    int(retention_days),
                    state_region,
                    now,
                ),
            )
            self._conn.commit()
            row = cur.execute("SELECT * FROM organizations WHERE id = ?", (oid,)).fetchone()
        return dict(row)

    def verify_organization(
        self,
        *,
        org_id: str,
        operator_user: dict[str, Any],
        status: str,
        evidence_note: str,
        enable_official_tax_receipts: bool = False,
    ) -> dict[str, Any]:
        """Operator verification gate. Never allows enabling official tax receipts while LIVE_FUNDRAISING_ENABLED=False."""
        PrivacyService.require_role(operator_user, {"charity_operator"})
        if status not in {"verified", "unverified", "suspended"}:
            raise OrganizationComplianceError(f"Invalid verification status: {status}")
        if enable_official_tax_receipts and not LIVE_FUNDRAISING_ENABLED:
            raise OrganizationComplianceError(
                "Official tax receipt issuance cannot be enabled while Phase 1 safety lock (LIVE_FUNDRAISING_ENABLED=False) is active."
            )

        now = utc_now_iso()
        with self._lock, self._conn:
            cur = self._conn.cursor()
            existing = cur.execute(
                "SELECT * FROM organizations WHERE id = ?", (org_id,)
            ).fetchone()
            if existing is None:
                raise OrganizationComplianceError(f"Organization not found: {org_id}")
            if (
                existing["entity_type"] == "independent_rescuer"
                and status == "verified"
                and existing["administering_charity_id"]
            ):
                adm = cur.execute(
                    "SELECT verification_status, entity_type, currency, jurisdiction FROM organizations WHERE id = ?",
                    (existing["administering_charity_id"],),
                ).fetchone()
                if (adm is None or adm["verification_status"] != "verified" or adm["entity_type"] != "registered_charity"
                    or adm["currency"] != existing["currency"] or adm["jurisdiction"] != existing["jurisdiction"]):
                    raise OrganizationComplianceError(
                        "Administering partner charity must be verified before approving an independent rescuer."
                    )

            cur.execute(
                """
                UPDATE organizations
                SET verification_status = ?, verified_by_operator_id = ?, verified_at = ?,
                    supporting_evidence_note = ?, official_tax_receipts_enabled = 0
                WHERE id = ?
                """,
                (status, operator_user["id"], now, evidence_note, org_id),
            )
            self._log_audit(
                cur,
                operator_user["id"],
                operator_user["role"],
                f"organization_{status}",
                "organization",
                org_id,
                {"evidence_note": evidence_note},
            )
            self._conn.commit()
            row = cur.execute("SELECT * FROM organizations WHERE id = ?", (org_id,)).fetchone()
        return dict(row)

    def review_funding_need(
        self,
        *,
        need_id: str,
        operator_user: dict[str, Any],
        decision: str,
        note: str = "",
    ) -> dict[str, Any]:
        """Mandatory human review gate before a need becomes eligible for donations/reversion grants."""
        PrivacyService.require_role(operator_user, {"charity_operator"})
        if decision not in {"approved", "rejected"}:
            raise ValueError("Decision must be 'approved' or 'rejected'")
        now = utc_now_iso()
        with self._lock, self._conn:
            cur = self._conn.cursor()
            need = need_route(cur, need_id)
            if need is None:
                raise ValueError("Funding need not found.")
            if decision == "approved" and not need["route_id"]:
                raise OrganizationComplianceError("The need requires a verified administering charity route.")
            cur.execute(
                """
                UPDATE funding_needs
                SET eligibility_status = ?, reviewed_by = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (decision, operator_user["id"], now, need_id),
            )
            self._log_audit(
                cur,
                operator_user["id"],
                operator_user["role"],
                f"need_{decision}",
                "funding_need",
                need_id,
                {"note": note},
            )
            self._conn.commit()
            row = cur.execute("SELECT * FROM funding_needs WHERE id = ?", (need_id,)).fetchone()
        return dict(row)

    def record_need_completion(
        self,
        *,
        need_id: str,
        actor_user: dict[str, Any],
        completion_note: str,
    ) -> dict[str, Any]:
        """Allow rescuer or operator to record simulated fulfillment evidence on a funded need."""
        PrivacyService.require_role(actor_user, {"rescuer", "charity_operator"})
        PrivacyService.validate_no_prohibited_pii({"completion_note": completion_note})
        now = utc_now_iso()
        status = "verified_completed" if actor_user["role"] == "charity_operator" else "fulfilled"
        with self._lock, self._conn:
            cur = self._conn.cursor()
            need = cur.execute("SELECT * FROM funding_needs WHERE id = ?", (need_id,)).fetchone()
            if need is None:
                raise ValueError(f"Funding need not found: {need_id}")
            if actor_user["role"] == "rescuer":
                PrivacyService.require_organization(actor_user, need["organization_id"])
            if need["funded_cents"] != need["target_cents"]:
                raise OrganizationComplianceError("Completion requires a fully funded need.")
            cur.execute(
                """
                UPDATE funding_needs
                SET completion_status = ?, completion_note = ?, completed_at = ?
                WHERE id = ?
                """,
                (status, completion_note, now, need_id),
            )
            self._log_audit(
                cur,
                actor_user["id"],
                actor_user["role"],
                f"need_completion_{status}",
                "funding_need",
                need_id,
                {"completion_note": completion_note},
            )
            self._conn.commit()
            row = cur.execute("SELECT * FROM funding_needs WHERE id = ?", (need_id,)).fetchone()
        return dict(row)
