"""Workstream 7 & Amendment: Simulated receipts, annual statements, and accounting exports."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from aifurgood.governance import utc_now_iso
from pawdividend.config import (
    LIVE_FUNDRAISING_ENABLED,
    PROTOTYPE_WATERMARK,
    LiveFundraisingDisabledError,
)


class ReceiptService:
    """Issues separated donor/sponsor acknowledgments, correction notices, annual statements, and exports."""

    def __init__(self, conn: sqlite3.Connection, lock: threading.Lock) -> None:
        self._conn = conn
        self._lock = lock

    @staticmethod
    def _receipt_id(prefix: str) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"{prefix}-SIM-{stamp}-{uuid.uuid4().hex[:6].upper()}"

    def issue_donor_acknowledgment(
        self,
        cur: sqlite3.Cursor,
        *,
        user_id: str,
        organization_id: str,
        campaign_id: str,
        contribution_id: str,
        donor_gift_cents: int,
        sponsor_match_info_cents: int,
        currency: str,
        need_title: str,
        animal_name: str | None,
        donor_display_name: str,
    ) -> dict[str, Any]:
        """Issue a donor acknowledgment strictly excluding sponsor match from donor_gift_cents."""
        if LIVE_FUNDRAISING_ENABLED:
            # Guardrail: production official receipts require explicit org verification & template approval
            org = cur.execute(
                "SELECT official_tax_receipts_enabled FROM organizations WHERE id = ?",
                (organization_id,),
            ).fetchone()
            if not org or not org["official_tax_receipts_enabled"]:
                raise LiveFundraisingDisabledError("Official tax receipt issuance disabled.")

        org_row = dict(
            cur.execute("SELECT * FROM organizations WHERE id = ?", (organization_id,)).fetchone()
        )
        jurisdiction = org_row["jurisdiction"]
        now = utc_now_iso()
        year = int(now[:4])
        rid = self._receipt_id("RCPT")

        if jurisdiction == "MY":
            tax_note = (
                f"Malaysia LHDN Section 44(6) Status: {org_row['tax_status']}. "
                "Non-deductible simulated acknowledgment; sponsor match recorded separately."
            )
            template_name = "MY_LHDN_S44_TEMPLATE_SIMULATED"
        else:
            tax_note = (
                f"US IRS Pub 1771 / IRC s170(f)(8) Context ({org_row['tax_status']}): "
                "No goods or services were provided in exchange for this simulated contribution."
            )
            template_name = "US_IRS_PUB1771_TEMPLATE_SIMULATED"

        independent_rescuer_note = ""
        if org_row["entity_type"] == "independent_rescuer" and org_row["administering_charity_id"]:
            adm = cur.execute(
                "SELECT legal_name, registration_number FROM organizations WHERE id = ?",
                (org_row["administering_charity_id"],),
            ).fetchone()
            if adm:
                independent_rescuer_note = (
                    f"Administered under partner charity control: {adm['legal_name']} ({adm['registration_number']}). "
                    "Independent rescuer is not a standalone tax-exempt charity."
                )

        payload = {
            "template_name": template_name,
            "currency": currency,
            "simulated_only": True,
            "watermark": PROTOTYPE_WATERMARK,
            "donor_display_name": donor_display_name,
            "operating_entity": org_row["legal_name"],
            "entity_type": org_row["entity_type"],
            "registration_type": org_row["registration_type"],
            "registration_number": org_row["registration_number"],
            "verification_status": org_row["verification_status"],
            "designated_need": need_title,
            "designated_animal": animal_name or "Shared Shelter Pool",
            "donor_personal_gift_cents": int(donor_gift_cents),
            "sponsor_match_informational_only_cents": int(sponsor_match_info_cents),
            "sponsor_match_included_in_donor_gift": False,
            "independent_rescuer_disclosure": independent_rescuer_note,
            "jurisdiction_tax_notice": tax_note,
            "official_tax_receipt_issued": False,
        }

        cur.execute(
            """
            INSERT INTO receipts (
                id, receipt_type, supersedes_receipt_id, jurisdiction, user_id,
                organization_id, campaign_id, contribution_id, tax_year,
                donor_gift_cents, sponsor_match_info_cents, currency,
                tax_deductible, official_tax_receipt, watermark, template_payload_json, issued_at
            )
            VALUES (?, 'donor_acknowledgment', NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?)
            """,
            (
                rid,
                jurisdiction,
                user_id,
                organization_id,
                campaign_id,
                contribution_id,
                year,
                int(donor_gift_cents),
                int(sponsor_match_info_cents),
                currency,
                PROTOTYPE_WATERMARK,
                json.dumps(payload, sort_keys=True),
                now,
            ),
        )
        return dict(cur.execute("SELECT * FROM receipts WHERE id = ?", (rid,)).fetchone())

    def issue_correction_notice(
        self,
        cur: sqlite3.Cursor,
        *,
        original_receipt_row: sqlite3.Row,
        kind: str,
        donor_adjustment_cents: int,
        sponsor_match_adjustment_cents: int,
    ) -> dict[str, Any]:
        """Issue an append-only correction notice for refunded or reversed contributions."""
        rid = self._receipt_id("CORR")
        now = utc_now_iso()
        year = original_receipt_row["tax_year"]
        orig_payload = json.loads(original_receipt_row["template_payload_json"])
        payload = {
            "simulated_only": True,
            "watermark": PROTOTYPE_WATERMARK,
            "correction_kind": kind,
            "currency": original_receipt_row["currency"],
            "supersedes_receipt_id": original_receipt_row["id"],
            "donor_adjustment_cents": -abs(int(donor_adjustment_cents)),
            "sponsor_match_adjustment_cents": -abs(int(sponsor_match_adjustment_cents)),
            "designated_need": orig_payload.get("designated_need"),
            "notice": f"Prior simulated acknowledgment voided due to simulated {kind}.",
        }
        cur.execute(
            """
            INSERT INTO receipts (
                id, receipt_type, supersedes_receipt_id, jurisdiction, user_id,
                organization_id, campaign_id, contribution_id, tax_year,
                donor_gift_cents, sponsor_match_info_cents, currency,
                tax_deductible, official_tax_receipt, watermark, template_payload_json, issued_at
            )
            VALUES (?, 'correction_notice', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, ?)
            """,
            (
                rid,
                original_receipt_row["id"],
                original_receipt_row["jurisdiction"],
                original_receipt_row["user_id"],
                original_receipt_row["organization_id"],
                original_receipt_row["campaign_id"],
                original_receipt_row["contribution_id"],
                year,
                -abs(int(donor_adjustment_cents)),
                -abs(int(sponsor_match_adjustment_cents)),
                original_receipt_row["currency"],
                PROTOTYPE_WATERMARK,
                json.dumps(payload, sort_keys=True),
                now,
            ),
        )
        return dict(cur.execute("SELECT * FROM receipts WHERE id = ?", (rid,)).fetchone())

    def issue_sponsor_statement(
        self,
        cur: sqlite3.Cursor,
        *,
        sponsor_user_id: str,
        organization_id: str | None,
        campaign_row: sqlite3.Row,
        grant_allocations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Issue separate sponsor matching & reversion settlement statement."""
        rid = self._receipt_id("SPRC")
        now = utc_now_iso()
        year = int(now[:4])
        jurisdiction = "US" if campaign_row["currency"] == "USD" else "MY"
        payload = {
            "simulated_only": True,
            "watermark": PROTOTYPE_WATERMARK,
            "currency": campaign_row["currency"],
            "sponsor_org_name": campaign_row["sponsor_org_name"],
            "campaign_title": campaign_row["title"],
            "committed_budget_cents": int(campaign_row["committed_budget_cents"]),
            "settled_budget_cents": int(campaign_row["settled_budget_cents"]),
            "matched_cents": int(campaign_row["matched_cents"]),
            "reverted_grant_cents": int(campaign_row["reverted_grant_cents"]),
            "unallocated_retained_cents": int(campaign_row["unallocated_retained_cents"]),
            "separate_admin_allowance_cents": int(campaign_row["admin_allowance_cents"]),
            "auto_reversion_consent": bool(campaign_row["auto_reversion_consent"]),
            "reversion_grant_allocations": grant_allocations,
            "official_tax_receipt_issued": False,
        }
        cur.execute(
            """
            INSERT INTO receipts (
                id, receipt_type, supersedes_receipt_id, jurisdiction, user_id,
                organization_id, campaign_id, contribution_id, tax_year,
                donor_gift_cents, sponsor_match_info_cents, currency,
                tax_deductible, official_tax_receipt, watermark, template_payload_json, issued_at
            )
            VALUES (?, 'sponsor_statement', NULL, ?, ?, ?, ?, NULL, ?, 0, ?, ?, 0, 0, ?, ?, ?)
            """,
            (
                rid,
                jurisdiction,
                sponsor_user_id,
                organization_id,
                campaign_row["id"],
                year,
                int(campaign_row["matched_cents"] + campaign_row["reverted_grant_cents"]),
                campaign_row["currency"],
                PROTOTYPE_WATERMARK,
                json.dumps(payload, sort_keys=True),
                now,
            ),
        )
        return dict(cur.execute("SELECT * FROM receipts WHERE id = ?", (rid,)).fetchone())

    def issue_sponsor_adjustment(
        self, cur: sqlite3.Cursor, *, campaign: sqlite3.Row, contribution: sqlite3.Row, kind: str,
    ) -> dict[str, Any]:
        original = cur.execute(
            "SELECT id, jurisdiction FROM receipts WHERE campaign_id = ? AND receipt_type = 'sponsor_statement'",
            (campaign["id"],),
        ).fetchone()
        if original is None:
            raise ValueError("Missing original sponsor settlement statement.")
        rid = self._receipt_id("ADJ")
        now = utc_now_iso()
        amount = contribution["matched_cents"]
        payload = {
            "simulated_only": True, "currency": campaign["currency"], "kind": kind,
            "sponsor_match_adjustment_cents": -amount, "returned_to_sponsor_cents": amount,
        }
        cur.execute(
            """INSERT INTO receipts (
                id, receipt_type, supersedes_receipt_id, jurisdiction, user_id, campaign_id,
                contribution_id, tax_year, sponsor_match_info_cents, currency,
                watermark, template_payload_json, issued_at
            ) VALUES (?, 'sponsor_adjustment', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (rid, original["id"], original["jurisdiction"], campaign["sponsor_user_id"], campaign["id"],
             contribution["id"], int(now[:4]), -amount, campaign["currency"],
             PROTOTYPE_WATERMARK, json.dumps(payload), now),
        )
        return dict(cur.execute("SELECT * FROM receipts WHERE id = ?", (rid,)).fetchone())

    def get_annual_statement(self, *, user_id: str, tax_year: int) -> dict[str, Any]:
        """Compile annual contribution statement separated cleanly from sponsor matching."""
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM receipts
                WHERE user_id = ? AND tax_year = ?
                ORDER BY issued_at ASC
                """,
                (user_id, int(tax_year)),
            ).fetchall()
            user = self._conn.execute(
                "SELECT id, display_name, role, jurisdiction FROM users WHERE id = ?", (user_id,)
            ).fetchone()

        receipts = [dict(r) for r in rows]
        net_donor_cents_by_currency: dict[str, int] = {}
        sponsor_info_cents_by_currency: dict[str, int] = {}
        for r in receipts:
            cur_code = r["currency"]
            if r["receipt_type"] in {"donor_acknowledgment", "correction_notice"}:
                net_donor_cents_by_currency[cur_code] = (
                    net_donor_cents_by_currency.get(cur_code, 0) + int(r["donor_gift_cents"])
                )
            if r["receipt_type"] == "donor_acknowledgment":
                sponsor_info_cents_by_currency[cur_code] = (
                    sponsor_info_cents_by_currency.get(cur_code, 0)
                    + int(r["sponsor_match_info_cents"])
                )
            elif r["receipt_type"] == "correction_notice":
                # Net down sponsor match info for refunded/reversed lines too
                payload = json.loads(r["template_payload_json"])
                sponsor_info_cents_by_currency[cur_code] = (
                    sponsor_info_cents_by_currency.get(cur_code, 0)
                    + int(payload.get("sponsor_match_adjustment_cents", 0))
                )

        return {
            "statement_id": f"ANNUAL-SIM-{tax_year}-{user_id}",
            "simulated_only": True,
            "watermark": PROTOTYPE_WATERMARK,
            "official_tax_statement": False,
            "user": dict(user) if user else {"id": user_id},
            "tax_year": int(tax_year),
            "net_personal_gifts_cents": net_donor_cents_by_currency,
            "sponsor_matched_informational_only_cents": sponsor_info_cents_by_currency,
            "receipt_count": len(receipts),
            "receipts": receipts,
        }

    def export_ledger_csv(self) -> str:
        """Export accounting ledger rows to standard RFC-4180 CSV."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, tx_ref, bucket, entry_type, currency, campaign_id, need_id, contribution_id, organization_id, administering_charity_id, amount_cents, direction, note, created_at FROM ledger_entries ORDER BY id ASC"
            ).fetchall()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "id",
                "tx_ref",
                "bucket",
                "entry_type",
                "currency",
                "campaign_id",
                "need_id",
                "contribution_id",
                "organization_id",
                "administering_charity_id",
                "amount_cents",
                "direction",
                "note",
                "created_at",
            ]
        )
        for r in rows:
            writer.writerow([
                "'" + value if isinstance(value, str) and (
                    value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@"))
                ) else value
                for value in r
            ])
        return buf.getvalue()

    def export_accounting_json(self) -> dict[str, Any]:
        """Export structured accounting & restricted-fund payload for reconciliation systems."""
        with self._lock:
            entries = [
                dict(r)
                for r in self._conn.execute("SELECT * FROM ledger_entries ORDER BY id ASC").fetchall()
            ]
            receipts = [
                dict(r)
                for r in self._conn.execute("SELECT * FROM receipts ORDER BY issued_at ASC").fetchall()
            ]
        return {
            "export_timestamp_utc": utc_now_iso(),
            "simulated_only": True,
            "watermark": PROTOTYPE_WATERMARK,
            "ledger_entries": entries,
            "receipts": receipts,
        }
