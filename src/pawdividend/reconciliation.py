"""Reconcile a single isolated sandbox database across all monetary dimensions."""

from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from typing import Any

from pawdividend.config import SUPPORTED_CURRENCIES, VALID_LEDGER_BUCKETS

POSTING_RULES = {
    "charitable_restricted": {
        ("settled_payment", "credit"), ("failed", "memo"), ("canceled", "memo"),
        ("allocation", "credit"), ("reversion_grant", "credit"),
        ("refund", "debit"), ("reversal", "debit"),
    },
    "sponsor_match_pool": {
        ("commitment", "memo"), ("settled_payment", "credit"),
        ("allocation", "debit"), ("reversion_grant", "debit"), ("unallocated_retained", "memo"),
        ("refund", "credit"), ("reversal", "credit"), ("sponsor_return", "debit"),
    },
    "platform_operating": {("operating_allowance", "credit")},
}
TERMINAL = {"expired_settled", "closed_with_post_close_adjustment", "closed"}


def reconcile(conn: sqlite3.Connection) -> dict[str, Any]:
    campaigns = {r["id"]: r for r in conn.execute("SELECT * FROM campaigns ORDER BY created_at, id")}
    needs = {r["id"]: r for r in conn.execute("SELECT * FROM funding_needs")}
    organizations = {r["id"]: r for r in conn.execute("SELECT * FROM organizations")}
    contributions = {r["id"]: r for r in conn.execute("SELECT * FROM contributions")}
    receipts = {r["id"]: r for r in conn.execute("SELECT * FROM receipts")}
    issues = []

    def check(valid: bool, code: str, record: str) -> None:
        if not valid:
            issues.append({"code": code, "record": record})

    totals = Counter()
    campaigns_posted = Counter()
    by_need = Counter()
    by_tx = defaultdict(Counter)
    by_contribution = defaultdict(Counter)
    by_fund = defaultdict(Counter)
    receipt_types = Counter()
    sponsor_statements = Counter()
    reservations = Counter()
    for e in conn.execute("SELECT * FROM ledger_entries"):
        code, bucket, direction = e["currency"], e["bucket"], e["direction"]
        cid, nid, oid, coid = e["campaign_id"], e["need_id"], e["organization_id"], e["contribution_id"]
        kind, amount, key = e["entry_type"], e["amount_cents"], str(e["id"])
        cmp, need, org, gift = campaigns.get(cid), needs.get(nid), organizations.get(oid), contributions.get(coid)
        check(bool(cmp and code == cmp["currency"]), "posting_campaign_currency", key)
        check((kind, direction) in POSTING_RULES[bucket], "unexpected_posting", key)
        if kind in {"failed", "canceled"}:
            check(amount == 0 and coid is not None, "nonsettled_posting", key)
        elif kind in {"allocation", "refund", "reversal", "sponsor_return"} or (
            bucket == "charitable_restricted" and kind == "settled_payment"
        ):
            check(amount > 0 and coid is not None, "missing_posting_contribution", key)
        if kind == "reversion_grant":
            check(amount > 0 and coid is None and nid is not None, "reversion_posting_route", key)
        if nid or bucket == "charitable_restricted":
            check(bool(need and org and code == need["currency"] == org["currency"]
                       and oid == need["organization_id"]), "posting_need_route", key)
            charity = organizations.get(e["administering_charity_id"])
            check(bool(charity and charity["entity_type"] == "registered_charity"
                       and charity["currency"] == code), "posting_administering_charity", key)
        if coid:
            check(bool(gift and (cid, nid, oid, code, e["administering_charity_id"]) == (
                gift["campaign_id"], gift["need_id"], gift["organization_id"], gift["currency"],
                gift["resolved_administering_charity_id"],
            )), "posting_contribution_route", key)
            by_contribution[coid][bucket, direction, kind] += amount
        totals[code, bucket, direction] += amount
        campaigns_posted[cid, code, bucket, direction, kind] += amount
        by_fund[code, oid, cid, nid, bucket][direction] += amount
        if bucket == "charitable_restricted":
            by_need[nid, code] += {"credit": amount, "debit": -amount, "memo": 0}[direction]
        if kind in {"allocation", "reversion_grant"}:
            by_tx[e["tx_ref"], code, cid, nid, oid, coid, kind][bucket, direction] += amount

    for key, pair in by_tx.items():
        check(len(pair) == 2 and pair["charitable_restricted", "credit"] ==
              pair["sponsor_match_pool", "debit"], "unpaired_restricted_transfer", key[0])

    for r in conn.execute("SELECT * FROM match_reservations"):
        g = contributions.get(r["contribution_id"])
        check(bool(g and (r["campaign_id"], r["need_id"], r["organization_id"],
                          r["resolved_administering_charity_id"], r["currency"], r["actor_user_id"]) ==
                   (g["campaign_id"], g["need_id"], g["organization_id"],
                    g["resolved_administering_charity_id"], g["currency"], g["actor_user_id"])),
              "reservation_route", r["id"])
        reservations[r["contribution_id"], r["status"]] += r["amount_cents"]
    for r in receipts.values():
        cid, coid, kind = r["campaign_id"], r["contribution_id"], r["receipt_type"]
        receipt_types[coid, kind] += 1
        cmp, gift = campaigns.get(cid), contributions.get(coid)
        check(bool(cmp and r["currency"] == cmp["currency"] and not r["official_tax_receipt"]
                   and not r["tax_deductible"]), "receipt_campaign_currency_or_tax_lock", r["id"])
        if kind == "sponsor_statement":
            sponsor_statements[cid] += 1
            check(bool(cmp and r["user_id"] == cmp["sponsor_user_id"] and r["donor_gift_cents"] == 0),
                  "sponsor_statement_owner", r["id"])
        elif kind == "sponsor_adjustment":
            original = receipts.get(r["supersedes_receipt_id"])
            check(bool(cmp and gift and original and original["receipt_type"] == "sponsor_statement"
                       and original["campaign_id"] == cid and r["user_id"] == cmp["sponsor_user_id"]
                       and r["donor_gift_cents"] == 0 and r["sponsor_match_info_cents"] == -gift["matched_cents"]),
                  "sponsor_adjustment_lineage", r["id"])
        elif gift:
            sign = -1 if kind == "correction_notice" else 1
            check((r["user_id"], r["organization_id"], r["currency"], cid) ==
                  (gift["donor_user_id"], gift["organization_id"], gift["currency"], gift["campaign_id"])
                  and r["donor_gift_cents"] == sign * gift["donor_amount_cents"]
                  and r["sponsor_match_info_cents"] == sign * gift["matched_cents"],
                  "donor_receipt_amount_or_owner", r["id"])
            if sign < 0:
                original = receipts.get(r["supersedes_receipt_id"])
                check(bool(original and original["receipt_type"] == "donor_acknowledgment"
                           and original["contribution_id"] == coid and original["tax_year"] == r["tax_year"]),
                      "donor_correction_lineage", r["id"])
        else:
            check(False, "missing_receipt_contribution", r["id"])

    for gid, g in contributions.items():
        n, c, org = needs.get(g["need_id"]), campaigns.get(g["campaign_id"]), organizations.get(g["organization_id"])
        check(bool(n and c and org and g["currency"] == n["currency"] == c["currency"] == org["currency"]
                   and g["need_id"] == g["designated_need_id"] and g["actor_user_id"] == g["donor_user_id"]
                   and g["organization_id"] == n["organization_id"]), "contribution_currency_or_designation", gid)
        state = g["payment_state"]
        unwind = {"refunded": "refund", "reversed": "reversal"}.get(state)
        posted = state == "settled_payment" or bool(unwind)
        donor = g["donor_amount_cents"] if posted else 0
        matched = g["matched_cents"]
        tx = by_contribution[gid]
        check(tx["charitable_restricted", "credit", "settled_payment"] == donor
              and tx["charitable_restricted", "credit", "allocation"] == matched
              and (posted or not matched)
              and 0 <= matched <= min(g["donor_amount_cents"], c["max_match_per_contrib_cents"] if c else 0)
              and reservations[gid, "committed"] == matched
              and receipt_types[gid, "donor_acknowledgment"] == int(posted)
              and receipt_types[gid, "correction_notice"] == int(bool(unwind)),
              "contribution_postings", gid)
        for kind in ("refund", "reversal"):
            check(tx["charitable_restricted", "debit", kind] == (donor + matched if unwind == kind else 0)
                  and tx["sponsor_match_pool", "credit", kind] == (matched if unwind == kind else 0),
                  "contribution_unwind", gid)
        returned = tx["sponsor_match_pool", "debit", "sponsor_return"]
        check(returned == (matched if receipt_types[gid, "sponsor_adjustment"] == 1 else 0)
              and (not returned or bool(unwind)), "post_close_return", gid)

    overfund = 0
    by_currency = {}
    for nid, n in needs.items():
        code = n["currency"]
        check(by_need[nid, code] == n["funded_cents"], "need_balance", nid)
        if not 0 <= n["funded_cents"] <= n["target_cents"]:
            overfund += 1
    for code in sorted(SUPPORTED_CURRENCIES):
        buckets = {}
        for bucket in sorted(VALID_LEDGER_BUCKETS):
            credits, debits, memos = (totals[code, bucket, direction] for direction in ("credit", "debit", "memo"))
            buckets[bucket] = {"credits_cents": credits, "debits_cents": debits,
                               "net_cents": credits - debits, "memos_cents": memos}
        by_currency[code] = {
            "buckets": buckets,
            "total_needs_funded_cents": sum(n["funded_cents"] for n in needs.values() if n["currency"] == code),
            "charitable_restricted_net_cents": buckets["charitable_restricted"]["net_cents"],
        }

    campaign_checks = []
    overspend = 0
    for cid, c in campaigns.items():
        code = c["currency"]
        pool = "sponsor_match_pool"
        used = sum(c[k] for k in ("matched_cents", "reverted_grant_cents", "unallocated_retained_cents",
                                  "reserved_match_cents", "returned_to_sponsor_cents",
                                  "post_close_pending_cents", "suspended_pending_cents"))
        rem = c["settled_budget_cents"] - used
        if rem < 0:
            overspend += 1
        valid = (
            rem >= 0 and (c["status"] not in TERMINAL or (rem == 0 and c["settled_at"] and not c["suspended_pending_cents"]))
            and sponsor_statements[cid] == int(c["status"] in TERMINAL)
            and 0 <= c["settled_budget_cents"] <= c["committed_budget_cents"]
            and campaigns_posted[cid, code, pool, "memo", "commitment"] == c["committed_budget_cents"]
            and campaigns_posted[cid, code, pool, "credit", "settled_payment"] == c["settled_budget_cents"]
            and campaigns_posted[cid, code, pool, "debit", "allocation"]
                - sum(campaigns_posted[cid, code, pool, "credit", k] for k in ("refund", "reversal")) == c["matched_cents"]
            and campaigns_posted[cid, code, pool, "debit", "reversion_grant"] == c["reverted_grant_cents"]
            and campaigns_posted[cid, code, pool, "memo", "unallocated_retained"] == c["unallocated_retained_cents"]
            and campaigns_posted[cid, code, pool, "debit", "sponsor_return"] == c["returned_to_sponsor_cents"]
            and campaigns_posted[cid, code, "platform_operating", "credit", "operating_allowance"] == c["admin_allowance_cents"]
            and sum(reservations[g["id"], "active"] for g in contributions.values() if g["campaign_id"] == cid)
                == c["reserved_match_cents"]
        )
        check(valid, "campaign_balance", cid)
        campaign_checks.append({**dict(c), "campaign_id": cid, "remaining_pool_cents": rem,
                                "admin_allowance_separated_cents": c["admin_allowance_cents"],
                                "reconciled_exact": valid})

    return {
        "reconciled_exact": not issues and not overfund and not overspend,
        "invariant_zero_overspend": overspend == overfund == 0,
        "invariant_charitable_net_matches_needs": (
            all(x["total_needs_funded_cents"] == x["charitable_restricted_net_cents"] for x in by_currency.values())
            and not any(x["code"] in {"need_balance", "posting_need_route"} for x in issues)
        ),
        "overspend_violations": overspend, "need_overfund_violations": overfund,
        "issues": issues, "by_currency": by_currency, "campaigns": campaign_checks,
        "restricted_funds": [
            {"currency": currency, "organization_id": org, "campaign_id": campaign, "need_id": need,
             "bucket": bucket, "credits_cents": t["credit"], "debits_cents": t["debit"], "memos_cents": t["memo"]}
            for (currency, org, campaign, need, bucket), t in by_fund.items()
        ],
    }
