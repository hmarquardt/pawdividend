"""Workstream 7 & Amendment: Integer-cent reconciliation ledger & campaign lifecycle engine."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from collections.abc import Callable
from typing import Any

from aifurgood.governance import utc_now_iso
from pawdividend.allocation_research import allocate_reversion_grants
from pawdividend.config import DEFAULT_MAX_PER_CONTRIBUTION_MATCH_CENTS, JURISDICTION_DEFAULT_CURRENCY, validate_currency
from pawdividend.eligibility import NEED_ROUTES, need_route
from pawdividend.payment_adapter import PaymentAdapter
from pawdividend.privacy import PrivacyService
from pawdividend.receipts import ReceiptService


class MatchUnavailableError(RuntimeError):
    """Raised when require_match=True and sponsor capacity is unavailable."""


class DonorRestrictionError(ValueError):
    """Raised when a contribution would violate donor designation or target limits."""


class LifecycleConflictError(ValueError):
    """Raised when the requested action conflicts with stored transaction intent or state."""


TERMINAL_CAMPAIGN_STATES = {"expired_settled", "closed_with_post_close_adjustment", "closed"}


class AccountingLedger:
    """Thread-safe integer-cent reconciliation ledger (NOT a store of monetary value)."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        lock: threading.Lock,
        payment_adapter: PaymentAdapter,
        receipts: ReceiptService,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._conn = conn
        self._lock = lock
        self._payment = payment_adapter
        self._receipts = receipts
        self._clock = clock

    def _audit(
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

    def _insert_ledger(
        self,
        cur: sqlite3.Cursor,
        *,
        tx_ref: str,
        bucket: str,
        entry_type: str,
        amount_cents: int,
        direction: str,
        note: str,
        campaign_id: str | None = None,
        need_id: str | None = None,
        contribution_id: str | None = None,
        organization_id: str | None = None,
        administering_charity_id: str | None = None,
    ) -> None:
        currency = cur.execute("SELECT currency FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()["currency"]
        if contribution_id:
            contribution = cur.execute(
                "SELECT currency, organization_id, resolved_administering_charity_id FROM contributions WHERE id = ?",
                (contribution_id,),
            ).fetchone()
            if contribution["currency"] != currency or contribution["organization_id"] != organization_id:
                raise LifecycleConflictError("Contribution posting has an inconsistent financial route.")
            administering_charity_id = contribution["resolved_administering_charity_id"]
        cur.execute(
            """
            INSERT INTO ledger_entries (
                tx_ref, bucket, entry_type, currency, campaign_id, need_id,
                contribution_id, organization_id, administering_charity_id, amount_cents, direction, note, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tx_ref,
                bucket,
                entry_type,
                currency,
                campaign_id,
                need_id,
                contribution_id,
                organization_id,
                administering_charity_id,
                int(amount_cents),
                direction,
                note,
                utc_now_iso(),
            ),
        )

    def create_campaign(
        self,
        *,
        campaign_id: str | None = None,
        sponsor_user: dict[str, Any],
        sponsor_org_name: str,
        title: str,
        currency: str,
        jurisdiction_scope: str,
        eligible_states: list[str],
        eligible_categories: list[str],
        max_match_per_contrib_cents: int = DEFAULT_MAX_PER_CONTRIBUTION_MATCH_CENTS,
        committed_budget_cents: int,
        admin_allowance_cents: int = 0,
        auto_reversion_consent: bool = False,
        settle_immediately: bool = True,
        duration_days: int = 30,
    ) -> dict[str, Any]:
        """Create a sponsor campaign defaulting to capped 1:1 matching and explicit consent."""
        PrivacyService.require_role(sponsor_user, {"sponsor", "charity_operator"})
        PrivacyService.validate_no_prohibited_pii({"sponsor_org_name": sponsor_org_name, "title": title})
        if committed_budget_cents <= 0 or max_match_per_contrib_cents <= 0:
            raise ValueError("Budget and max match cap must be positive integer minor units.")
        if admin_allowance_cents < 0:
            raise ValueError("Admin allowance must be non-negative.")

        currency = validate_currency(currency)
        if jurisdiction_scope != "BOTH" and JURISDICTION_DEFAULT_CURRENCY.get(jurisdiction_scope) != currency:
            raise DonorRestrictionError("Campaign currency is incompatible with its jurisdiction scope.")
        if admin_allowance_cents and not settle_immediately:
            raise LifecycleConflictError("Operating allowance requires simulated settlement.")
        cid = campaign_id or f"cmp_{uuid.uuid4().hex}"
        now_dt = self._clock()
        now = now_dt.isoformat()
        expires = (now_dt + timedelta(days=max(1, int(duration_days)))).isoformat()
        consent_ts = now if auto_reversion_consent else None

        settled_cents = 0
        status = "draft_committed"
        pay_event = None
        if settle_immediately:
            pay_event = self._payment.settle(committed_budget_cents, currency, f"SPONSOR-{cid}")
            if pay_event.state == "settled_payment":
                settled_cents = int(committed_budget_cents)
                status = "active"

        with self._lock:
            cur = self._conn.cursor()
            cur.execute("BEGIN IMMEDIATE")
            try:
                cur.execute(
                    """
                    INSERT INTO campaigns (
                        id, sponsor_user_id, sponsor_org_name, title, currency,
                        jurisdiction_scope, eligible_states_json, eligible_categories_json,
                        match_ratio_num, match_ratio_den, max_match_per_contrib_cents,
                        committed_budget_cents, settled_budget_cents, reserved_match_cents,
                        matched_cents, reverted_grant_cents, unallocated_retained_cents,
                        admin_allowance_cents, auto_reversion_consent, consent_recorded_at,
                        status, starts_at, expires_at, settled_by_operator_id, settled_at, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?, ?, ?, 0, 0, 0, 0, ?, ?, ?, ?, ?, ?, NULL, NULL, ?)
                    """,
                    (
                        cid,
                        sponsor_user["id"],
                        sponsor_org_name,
                        title,
                        currency.upper(),
                        jurisdiction_scope.upper(),
                        json.dumps(eligible_states),
                        json.dumps(eligible_categories),
                        int(max_match_per_contrib_cents),
                        int(committed_budget_cents),
                        int(settled_cents),
                        int(admin_allowance_cents),
                        1 if auto_reversion_consent else 0,
                        consent_ts,
                        status,
                        now,
                        expires,
                        now,
                    ),
                )
                self._insert_ledger(
                    cur,
                    tx_ref=f"CMT-{cid}",
                    bucket="sponsor_match_pool",
                    entry_type="commitment",
                    amount_cents=committed_budget_cents,
                    direction="memo",
                    campaign_id=cid,
                    note="Non-cash sponsor commitment logged (NOT counted as received donation).",
                )
                if pay_event and settled_cents > 0:
                    self._insert_ledger(
                        cur,
                        tx_ref=pay_event.gateway_ref,
                        bucket="sponsor_match_pool",
                        entry_type="settled_payment",
                        amount_cents=settled_cents,
                        direction="credit",
                        campaign_id=cid,
                        note="Simulated sponsor matching pool funded (1:1 capped default).",
                    )
                if admin_allowance_cents > 0:
                    self._insert_ledger(
                        cur,
                        tx_ref=f"ADM-{cid}",
                        bucket="platform_operating",
                        entry_type="operating_allowance",
                        amount_cents=admin_allowance_cents,
                        direction="credit",
                        campaign_id=cid,
                        note="Explicitly separated sponsor administrative allowance (zero charitable gift deduction).",
                    )
                self._audit(
                    cur,
                    sponsor_user["id"],
                    sponsor_user["role"],
                    "campaign_created",
                    "campaign",
                    cid,
                    {
                        "committed_budget_cents": committed_budget_cents,
                        "settled_budget_cents": settled_cents,
                        "auto_reversion_consent": bool(auto_reversion_consent),
                        "admin_allowance_cents": admin_allowance_cents,
                    },
                )
                self._conn.commit()
                row = dict(cur.execute("SELECT * FROM campaigns WHERE id = ?", (cid,)).fetchone())
                return row
            except Exception:
                self._conn.rollback()
                raise

    @staticmethod
    def _remaining_pool(cmp_row: sqlite3.Row) -> int:
        return (
            int(cmp_row["settled_budget_cents"])
            - int(cmp_row["reserved_match_cents"])
            - int(cmp_row["matched_cents"])
            - int(cmp_row["reverted_grant_cents"])
            - int(cmp_row["unallocated_retained_cents"])
            - int(cmp_row["returned_to_sponsor_cents"])
            - int(cmp_row["post_close_pending_cents"])
            - int(cmp_row["suspended_pending_cents"])
        )

    @staticmethod
    def _is_in_scope(need: sqlite3.Row, campaign: sqlite3.Row) -> bool:
        if need["currency"] != campaign["currency"]:
            return False
        scope = campaign["jurisdiction_scope"]
        if scope not in {"BOTH", need["org_jurisdiction"]}:
            return False
        states = json.loads(campaign["eligible_states_json"])
        categories = json.loads(campaign["eligible_categories_json"])
        return ("ALL" in states or need["state_region"] in states) and (
            "ALL" in categories or need["category"] in categories
        )

    @staticmethod
    def _match_window_open(campaign: sqlite3.Row, now: datetime) -> bool:
        return (
            campaign["status"] == "active"
            and datetime.fromisoformat(campaign["starts_at"]) <= now
            and now < datetime.fromisoformat(campaign["expires_at"])
        )

    def process_contribution(
        self,
        *,
        donor_user: dict[str, Any],
        campaign_id: str,
        need_id: str,
        donor_amount_cents: int,
        idempotency_key: str,
        currency: str,
        payment_outcome: str = "settled",
        require_match: bool = False,
    ) -> dict[str, Any]:
        """Atomically process a sandbox contribution honoring idempotency, donor restriction & caps."""
        PrivacyService.require_role(donor_user, {"donor", "sponsor", "charity_operator"})
        currency = validate_currency(currency)
        if payment_outcome not in {"settled", "failed", "canceled"}:
            raise ValueError("Unsupported simulated payment outcome.")
        request_hash = hashlib.sha256(json.dumps([
            donor_user["id"], campaign_id, need_id, currency, donor_amount_cents,
            payment_outcome, require_match,
        ]).encode()).hexdigest()
        if not idempotency_key or not idempotency_key.strip():
            raise ValueError("idempotency_key is required for every contribution.")
        if donor_amount_cents <= 0 or donor_amount_cents > 10_000_000:
            raise ValueError("donor_amount_cents must be between 1 and 10,000,000 minor units.")

        with self._lock:
            cur = self._conn.cursor()
            cur.execute("BEGIN IMMEDIATE")
            try:
                existing = cur.execute(
                    "SELECT * FROM contributions WHERE actor_user_id = ? AND idempotency_key = ?",
                    (donor_user["id"], idempotency_key),
                ).fetchone()
                if existing is not None:
                    if existing["request_hash"] != request_hash:
                        raise LifecycleConflictError("This checkout key already belongs to different payment details.")
                    rcpt = cur.execute(
                        "SELECT * FROM receipts WHERE contribution_id = ? AND receipt_type = 'donor_acknowledgment'",
                        (existing["id"],),
                    ).fetchone()
                    self._conn.commit()
                    return {
                        "idempotent_replay": True,
                        "contribution": dict(existing),
                        "receipt": dict(rcpt) if rcpt else None,
                    }

                cmp_row = cur.execute(
                    "SELECT * FROM campaigns WHERE id = ?", (campaign_id,)
                ).fetchone()
                if cmp_row is None:
                    raise ValueError(f"Campaign not found: {campaign_id}")

                need_row = need_route(cur, need_id)
                if need_row is None:
                    raise ValueError("Funding need not found.")
                if currency != cmp_row["currency"] or currency != need_row["currency"]:
                    raise DonorRestrictionError("Gift, campaign, and designated need must use the same currency.")
                if (
                    need_row["eligibility_status"] != "approved" or not need_row["route_id"]
                    or need_row["completion_status"] == "verified_completed"
                ):
                    raise DonorRestrictionError("The designated need has no currently eligible charity route.")
                remaining_need = int(need_row["target_cents"]) - int(need_row["funded_cents"])
                if remaining_need <= 0:
                    raise DonorRestrictionError(
                        "Designated need is already 100% funded; donor gift will not be silently redirected."
                    )
                if donor_amount_cents > remaining_need:
                    raise DonorRestrictionError(
                        f"Contribution ({donor_amount_cents}) exceeds remaining need ({remaining_need}) for this designated beneficiary; surplus is never silently redirected."
                    )

                contrib_id = f"cnt_{uuid.uuid4().hex}"
                now_dt = self._clock()
                now = now_dt.isoformat()
                match_cents = 0
                if payment_outcome == "settled":
                    if self._match_window_open(cmp_row, now_dt) and self._is_in_scope(need_row, cmp_row):
                        match_cents = max(0, min(
                            donor_amount_cents, cmp_row["max_match_per_contrib_cents"],
                            self._remaining_pool(cmp_row), remaining_need - donor_amount_cents,
                        ))
                    if require_match and not match_cents:
                        raise MatchUnavailableError("No positive match is available for this gift.")
                pay_evt = self._payment.settle(donor_amount_cents, currency, contrib_id, outcome=payment_outcome)
                expected = {"settled": "settled_payment", "failed": "failed", "canceled": "canceled"}[payment_outcome]
                if (pay_evt.state, pay_evt.currency, pay_evt.amount_cents, pay_evt.simulated) != (
                    expected, currency, donor_amount_cents, True,
                ):
                    raise LifecycleConflictError("Simulated payment does not match the requested obligation.")
                cur.execute(
                    """
                    INSERT INTO contributions (
                        id, idempotency_key, actor_user_id, request_hash, campaign_id, need_id,
                        organization_id, resolved_administering_charity_id, donor_user_id,
                        currency, donor_amount_cents, matched_cents, payment_state,
                        gateway_ref, designated_need_id, created_at, settled_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        contrib_id, idempotency_key, donor_user["id"], request_hash, campaign_id, need_id,
                        need_row["organization_id"], need_row["route_id"], donor_user["id"], currency,
                        donor_amount_cents, match_cents, pay_evt.state, pay_evt.gateway_ref, need_id,
                        now, now if payment_outcome == "settled" else None, now,
                    ),
                )
                if payment_outcome != "settled":
                    self._insert_ledger(
                        cur, tx_ref=pay_evt.gateway_ref, bucket="charitable_restricted",
                        entry_type=pay_evt.state, amount_cents=0, direction="memo",
                        campaign_id=campaign_id, need_id=need_id, contribution_id=contrib_id,
                        organization_id=need_row["organization_id"], note=pay_evt.message,
                    )
                    self._audit(cur, donor_user["id"], donor_user["role"], f"contribution_{pay_evt.state}",
                                "contribution", contrib_id, {"need_id": need_id, "currency": currency})
                    self._conn.commit()
                    return {"idempotent_replay": False, "contribution": dict(cur.execute(
                        "SELECT * FROM contributions WHERE id = ?", (contrib_id,),
                    ).fetchone()), "receipt": None}

                if match_cents:
                    cur.execute(
                        """
                        INSERT INTO match_reservations (
                            id, campaign_id, need_id, contribution_id, actor_user_id, organization_id,
                            resolved_administering_charity_id, currency, amount_cents, status, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'committed', ?, ?)
                        """,
                        (f"res_{contrib_id}", campaign_id, need_id, contrib_id, donor_user["id"],
                         need_row["organization_id"], need_row["route_id"], currency, match_cents, now, now),
                    )
                cur.execute(
                    """
                    UPDATE funding_needs
                    SET funded_cents = funded_cents + ?,
                        completion_status = CASE WHEN funded_cents + ? >= target_cents THEN 'fulfilled' ELSE completion_status END
                    WHERE id = ?
                    """,
                    (int(donor_amount_cents + match_cents), int(donor_amount_cents + match_cents), need_id),
                )
                self._insert_ledger(
                    cur,
                    tx_ref=pay_evt.gateway_ref,
                    bucket="charitable_restricted",
                    entry_type="settled_payment",
                    amount_cents=donor_amount_cents,
                    direction="credit",
                    campaign_id=campaign_id,
                    need_id=need_id,
                    contribution_id=contrib_id,
                    organization_id=need_row["organization_id"],
                    note=f"Simulated designated contribution to {need_id} (strictly restricted).",
                )
                if match_cents > 0:
                    cur.execute(
                        "UPDATE campaigns SET matched_cents = matched_cents + ? WHERE id = ?",
                        (int(match_cents), campaign_id),
                    )
                    self._insert_ledger(
                        cur,
                        tx_ref=f"MCH-{contrib_id}",
                        bucket="sponsor_match_pool",
                        entry_type="allocation",
                        amount_cents=match_cents,
                        direction="debit",
                        campaign_id=campaign_id,
                        need_id=need_id,
                        contribution_id=contrib_id,
                        organization_id=need_row["organization_id"],
                        note="Capped 1:1 sponsor match allocation.",
                    )
                    self._insert_ledger(
                        cur,
                        tx_ref=f"MCH-{contrib_id}",
                        bucket="charitable_restricted",
                        entry_type="allocation",
                        amount_cents=match_cents,
                        direction="credit",
                        campaign_id=campaign_id,
                        need_id=need_id,
                        contribution_id=contrib_id,
                        organization_id=need_row["organization_id"],
                        note="Restricted sponsor match credited to designated need.",
                    )

                receipt = self._receipts.issue_donor_acknowledgment(
                    cur,
                    user_id=donor_user["id"],
                    organization_id=need_row["organization_id"],
                    campaign_id=campaign_id,
                    contribution_id=contrib_id,
                    donor_gift_cents=donor_amount_cents,
                    sponsor_match_info_cents=match_cents,
                    currency=cmp_row["currency"],
                    need_title=need_row["title"],
                    animal_name=need_row["animal_name"],
                    donor_display_name=donor_user["display_name"],
                )
                self._audit(
                    cur,
                    donor_user["id"],
                    donor_user["role"],
                    "contribution_settled",
                    "contribution",
                    contrib_id,
                    {
                        "need_id": need_id,
                        "donor_amount_cents": donor_amount_cents,
                        "matched_cents": match_cents,
                        "receipt_id": receipt["id"],
                    },
                )
                self._conn.commit()
                return {
                    "idempotent_replay": False,
                    "contribution": dict(
                        cur.execute("SELECT * FROM contributions WHERE id = ?", (contrib_id,)).fetchone()
                    ),
                    "receipt": receipt,
                }
            except Exception:
                self._conn.rollback()
                raise

    def refund_or_reverse_contribution(
        self,
        *,
        contribution_id: str,
        operator_user: dict[str, Any],
        kind: str = "refund",
        reason: str = "Simulated reversal/refund test",
    ) -> dict[str, Any]:
        """Process a simulated refund or payment reversal, updating balances and issuing correction notice."""
        PrivacyService.require_role(operator_user, {"charity_operator"})
        if kind not in {"refund", "reversal"}:
            raise ValueError("kind must be 'refund' or 'reversal'")

        with self._lock:
            cur = self._conn.cursor()
            cur.execute("BEGIN IMMEDIATE")
            try:
                c = cur.execute(
                    "SELECT * FROM contributions WHERE id = ?", (contribution_id,)
                ).fetchone()
                if c is None:
                    raise ValueError(f"Contribution not found: {contribution_id}")
                if c["payment_state"] != "settled_payment":
                    raise ValueError(f"Cannot {kind} contribution in state '{c['payment_state']}'")

                need = cur.execute(
                    "SELECT * FROM funding_needs WHERE id = ?", (c["need_id"],)
                ).fetchone()
                pay_evt = self._payment.refund_or_reverse(
                    c["gateway_ref"], int(c["donor_amount_cents"]), c["currency"], kind=kind
                )
                total_unwind = int(c["donor_amount_cents"]) + int(c["matched_cents"])
                now = utc_now_iso()

                cur.execute(
                    """
                    UPDATE contributions
                    SET payment_state = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (pay_evt.state, now, contribution_id),
                )
                cur.execute(
                    """
                    UPDATE funding_needs
                    SET funded_cents = funded_cents - ?,
                        completion_status = CASE WHEN funded_cents - ? < target_cents THEN 'open' ELSE completion_status END
                    WHERE id = ?
                    """,
                    (total_unwind, total_unwind, c["need_id"]),
                )
                self._insert_ledger(
                    cur,
                    tx_ref=pay_evt.gateway_ref,
                    bucket="charitable_restricted",
                    entry_type=kind,
                    amount_cents=total_unwind,
                    direction="debit",
                    campaign_id=c["campaign_id"],
                    need_id=c["need_id"],
                    contribution_id=contribution_id,
                    organization_id=need["organization_id"],
                    note=f"Simulated {kind} unwinding contribution & match: {reason}",
                )
                if int(c["matched_cents"]) > 0:
                    cur.execute(
                        "UPDATE campaigns SET matched_cents = matched_cents - ? WHERE id = ?",
                        (int(c["matched_cents"]), c["campaign_id"]),
                    )
                    self._insert_ledger(
                        cur,
                        tx_ref=pay_evt.gateway_ref,
                        bucket="sponsor_match_pool",
                        entry_type=kind,
                        amount_cents=int(c["matched_cents"]),
                        direction="credit",
                        campaign_id=c["campaign_id"],
                        need_id=c["need_id"],
                        contribution_id=contribution_id,
                        organization_id=need["organization_id"],
                        note=f"Sponsor match returned to pool following simulated {kind}.",
                    )

                sponsor_adjustment = None
                campaign = cur.execute("SELECT * FROM campaigns WHERE id = ?", (c["campaign_id"],)).fetchone()
                if c["matched_cents"] and campaign["status"] in TERMINAL_CAMPAIGN_STATES:
                    cur.execute(
                        """UPDATE campaigns SET returned_to_sponsor_cents = returned_to_sponsor_cents + ?,
                           status = 'closed_with_post_close_adjustment' WHERE id = ?""",
                        (c["matched_cents"], c["campaign_id"]),
                    )
                    self._insert_ledger(
                        cur, tx_ref=pay_evt.gateway_ref, bucket="sponsor_match_pool",
                        entry_type="sponsor_return", amount_cents=c["matched_cents"], direction="debit",
                        campaign_id=c["campaign_id"], need_id=c["need_id"], contribution_id=contribution_id,
                        organization_id=c["organization_id"], note="Simulated return of released post-close match.",
                    )
                    sponsor_adjustment = self._receipts.issue_sponsor_adjustment(
                        cur, campaign=campaign, contribution=c, kind=kind,
                    )

                if c["matched_cents"] and campaign["status"] == "expired_suspended_pending":
                    cur.execute(
                        "UPDATE campaigns SET suspended_pending_cents = suspended_pending_cents + ? WHERE id = ?",
                        (c["matched_cents"], c["campaign_id"]),
                    )

                orig_rcpt = cur.execute(
                    "SELECT * FROM receipts WHERE contribution_id = ? AND receipt_type = 'donor_acknowledgment'",
                    (contribution_id,),
                ).fetchone()
                corr = None
                if orig_rcpt is not None:
                    corr = self._receipts.issue_correction_notice(
                        cur,
                        original_receipt_row=orig_rcpt,
                        kind=kind,
                        donor_adjustment_cents=int(c["donor_amount_cents"]),
                        sponsor_match_adjustment_cents=int(c["matched_cents"]),
                    )
                self._audit(
                    cur,
                    operator_user["id"],
                    operator_user["role"],
                    f"contribution_{kind}",
                    "contribution",
                    contribution_id,
                    {"reason": reason, "unwound_cents": total_unwind},
                )
                self._conn.commit()
                return {
                    "contribution": dict(
                        cur.execute("SELECT * FROM contributions WHERE id = ?", (contribution_id,)).fetchone()
                    ),
                    "correction_receipt": corr,
                    "sponsor_adjustment": sponsor_adjustment,
                }
            except Exception:
                self._conn.rollback()
                raise

    def expire_and_settle_campaign(
        self,
        *,
        campaign_id: str,
        operator_user: dict[str, Any],
        grant_authorized: bool = False,
        early_close_reason: str | None = None,
    ) -> dict[str, Any]:
        """Close a match window and post consented grants when all routes remain eligible."""
        PrivacyService.require_role(operator_user, {"charity_operator"})
        if early_close_reason is not None:
            early_close_reason = early_close_reason.strip()
            if len(early_close_reason) < 3:
                raise ValueError("Give a reason for closing the matching window early.")
            PrivacyService.validate_no_prohibited_pii({"early_close_reason": early_close_reason})

        with self._lock, self._conn:
            cur = self._conn.cursor()
            cur.execute("BEGIN IMMEDIATE")
            campaign = cur.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()
            if campaign is None:
                raise ValueError("Campaign not found.")
            if campaign["status"] in TERMINAL_CAMPAIGN_STATES:
                return {"already_settled": True, "campaign": dict(campaign), "reversion_allocations": []}

            now = self._clock()
            closing = campaign["status"] in {"active", "draft_committed"}
            early = closing and now < datetime.fromisoformat(campaign["expires_at"])
            if early and not early_close_reason:
                raise LifecycleConflictError("Matching is still open. Use early close and record a reason.")
            if campaign["reserved_match_cents"]:
                raise LifecycleConflictError("Outstanding reservations must resolve before settlement.")

            unused = self._remaining_pool(campaign) + campaign["suspended_pending_cents"]
            if unused < 0:
                raise LifecycleConflictError("Campaign balance is inconsistent.")

            scoped = [
                n for n in cur.execute(NEED_ROUTES + " WHERE fn.eligibility_status = 'approved'")
                if self._is_in_scope(n, campaign)
            ]
            # Historic allocations retain the original route even if a beneficiary is now ineligible.
            unresolved_route = cur.execute(
                """
                SELECT 1 FROM ledger_entries e
                LEFT JOIN organizations charity ON charity.id = e.administering_charity_id
                LEFT JOIN organizations beneficiary ON beneficiary.id = e.organization_id
                LEFT JOIN funding_needs need ON need.id = e.need_id
                LEFT JOIN contributions c ON c.id = e.contribution_id
                WHERE e.campaign_id = ? AND e.bucket = 'charitable_restricted'
                  AND e.direction = 'credit' AND e.entry_type IN ('settled_payment','allocation','reversion_grant')
                  AND (e.contribution_id IS NULL OR c.payment_state = 'settled_payment')
                  AND (charity.verification_status IS NOT 'verified'
                       OR beneficiary.verification_status IS NOT 'verified'
                       OR need.eligibility_status IS NOT 'approved')
                LIMIT 1
                """,
                (campaign_id,),
            ).fetchone()
            allocations = []
            retained = 0
            held = 0
            status = "closed" if campaign["status"] == "draft_committed" else "expired_settled"
            reason = "unfunded_commitment_closed" if status == "closed" else "pool_accounted"
            if unresolved_route or (
                unused and campaign["auto_reversion_consent"]
                and any(not n["route_id"] and n["target_cents"] > n["funded_cents"] for n in scoped)
            ):
                status, reason, held = "expired_suspended_pending", "beneficiary_route_unavailable", unused
            elif unused and campaign["auto_reversion_consent"] and not grant_authorized:
                status, reason = "expired_pending_authorization", "operator_grant_authorization_pending"
            elif unused and not campaign["auto_reversion_consent"]:
                retained, reason = unused, "no_reversion_consent_sponsor_retained"
            elif unused:
                eligible = [
                    {**dict(n), "remaining_cents": n["target_cents"] - n["funded_cents"]}
                    for n in scoped if n["route_id"] and n["completion_status"] != "verified_completed"
                ]
                for award in allocate_reversion_grants(eligible, budget_cents=unused):
                    target = award["candidate"]
                    amount = award["grant_cents"]
                    cur.execute(
                        """UPDATE funding_needs SET funded_cents = funded_cents + ?,
                           completion_status = CASE WHEN funded_cents + ? = target_cents
                                                    THEN 'fulfilled' ELSE completion_status END
                           WHERE id = ?""",
                        (amount, amount, target["id"]),
                    )
                    for bucket, direction in (("sponsor_match_pool", "debit"), ("charitable_restricted", "credit")):
                        self._insert_ledger(
                            cur, tx_ref=f"REV-{campaign_id}-{target['id']}", bucket=bucket, direction=direction,
                            entry_type="reversion_grant", amount_cents=amount, campaign_id=campaign_id,
                            need_id=target["id"], organization_id=target["organization_id"],
                            administering_charity_id=target["route_id"], note="Consented and authorized restricted reversion grant.",
                        )
                    allocations.append({
                        "need_id": target["id"], "title": target["title"],
                        "animal_name": target["animal_name"] or "Shared Shelter",
                        "organization_id": target["organization_id"], "organization_name": target["org_name"],
                        "administering_charity_id": target["route_id"], "currency": target["currency"],
                        "grant_cents": amount, "priority_score": award["priority_score"],
                        "explanation": (
                            f"Documented welfare score {float(target['welfare_need_score']):.2f} ranks "
                            f"this need highest among remaining candidates; the organization rotation "
                            f"penalty reduces repeat awards to the same organization; the grant is the "
                            f"smaller of the need's remaining {int(target['remaining_cents'])} and the "
                            f"pool still available at that step. Only the sponsor's unused pool and "
                            f"consented, operator-authorised reversion are ever allocated."
                        ),
                    })
                retained = unused - sum(a["grant_cents"] for a in allocations)
                reason = "unallocated_ineligible_retained" if retained else "fully_reverted_to_eligible_needs"
            if retained:
                self._insert_ledger(
                    cur, tx_ref=f"RET-{campaign_id}", bucket="sponsor_match_pool", direction="memo",
                    entry_type="unallocated_retained", amount_cents=retained,
                    campaign_id=campaign_id, note=reason,
                )

            cur.execute(
                """
                UPDATE campaigns SET reverted_grant_cents = reverted_grant_cents + ?,
                    unallocated_retained_cents = unallocated_retained_cents + ?,
                    suspended_pending_cents = ?, status = ?,
                    early_closed = MAX(early_closed, ?),
                    early_close_reason = CASE WHEN ? THEN ? ELSE early_close_reason END,
                    settled_by_operator_id = ?, settled_at = ?
                WHERE id = ?
                """,
                (sum(a["grant_cents"] for a in allocations), retained, held, status,
                 int(early), early, early_close_reason if early else "", operator_user["id"],
                 now.isoformat() if status in TERMINAL_CAMPAIGN_STATES else None, campaign_id),
            )
            updated = cur.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()
            statement = None
            if status in TERMINAL_CAMPAIGN_STATES:
                statement = self._receipts.issue_sponsor_statement(
                    cur, sponsor_user_id=campaign["sponsor_user_id"], organization_id=None,
                    campaign_row=updated, grant_allocations=allocations,
                )
            self._audit(cur, operator_user["id"], operator_user["role"], "campaign_close_review",
                        "campaign", campaign_id, {"status": status, "reason": reason,
                                                "currency": campaign["currency"], "held_minor_units": held,
                                                "early_close_reason": early_close_reason if early else None})
            return {
                "already_settled": False, "campaign": dict(updated), "reversion_allocations": allocations,
                "retention_reason": reason, "sponsor_statement": statement,
            }

    def quote_match(
        self, *, campaign_id: str, need_id: str, donor_amount_cents: int,
    ) -> dict[str, Any]:
        """Pure, no-write match quote for integrating systems and UI explanations."""
        if donor_amount_cents <= 0:
            raise ValueError("donor_amount_cents must be positive.")
        with self._lock:
            cur = self._conn.cursor()
            campaign = cur.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()
            if campaign is None:
                raise ValueError(f"Campaign not found: {campaign_id}")
            need = need_route(cur, need_id)
            if need is None:
                raise ValueError("Funding need not found.")
            now = self._clock()
            reasons: list[str] = []
            currency_ok = campaign["currency"] == need["currency"]
            if not currency_ok:
                reasons.append("Gift, campaign and need must share one currency.")
            in_scope = self._is_in_scope(need, campaign)
            if not in_scope:
                reasons.append("Need is outside the campaign's jurisdiction, state or category scope.")
            window_open = self._match_window_open(campaign, now)
            if not window_open:
                reasons.append("The match window is not open at the current UTC time.")
            eligible = (
                need["eligibility_status"] == "approved" and bool(need["route_id"])
                and need["completion_status"] != "verified_completed"
            )
            if not eligible:
                reasons.append("Need is not currently eligible for a verified charity route.")
            remaining_need = int(need["target_cents"]) - int(need["funded_cents"])
            if donor_amount_cents > remaining_need:
                reasons.append("Gift exceeds the need's remaining balance.")
            match_cents = 0
            if currency_ok and in_scope and window_open and eligible and donor_amount_cents <= remaining_need:
                match_cents = max(0, min(
                    int(donor_amount_cents), int(campaign["max_match_per_contrib_cents"]),
                    self._remaining_pool(campaign), remaining_need - int(donor_amount_cents),
                ))
                reasons.append(
                    "Match is the smallest of the gift, the per-contribution cap, the unallocated "
                    "sponsor pool and the need's room above the donor gift."
                )
            return {
                "campaign_id": campaign_id,
                "need_id": need_id,
                "currency": campaign["currency"],
                "donor_amount_cents": int(donor_amount_cents),
                "match_cents": int(match_cents),
                "match_ratio": "1:1 capped",
                "remaining_pool_cents": self._remaining_pool(campaign),
                "remaining_need_cents": remaining_need,
                "match_window_open": window_open,
                "in_scope": in_scope,
                "reasons": reasons,
                "written": False,
            }

    def reconcile(self) -> dict[str, Any]:
        """Check balances and posting lineage within this workspace."""
        from pawdividend.reconciliation import reconcile

        with self._lock:
            return reconcile(self._conn)
