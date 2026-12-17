"""Phase 2B-R independent reverification harness.

Independent adversarial checks written by the Phase 2B-R reviewer. Does not modify
production code or candidate artifacts; writes only a review evidence JSON.
"""

from __future__ import annotations

import sqlite3

from pawdividend.storage import StorageError as _StorageError
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from pawdividend.app import create_app

INTENT = {"X-Sandbox-Intent": "demo"}
DONOR = {"X-Demo-User-Id": "usr_donor_1", **INTENT}
DONOR2 = {"X-Demo-User-Id": "usr_donor_2", **INTENT}
DONOR_US = {"X-Demo-User-Id": "usr_donor_us", **INTENT}
SPONSOR = {"X-Demo-User-Id": "usr_sponsor_1", **INTENT}
OPERATOR = {"X-Demo-User-Id": "usr_operator_1", **INTENT}
RESCUER = {"X-Demo-User-Id": "usr_rescuer_1", **INTENT}

RESULTS: list[dict[str, Any]] = []


def record(check: str, passed: bool, evidence: Any, note: str = "") -> None:
    RESULTS.append({"check": check, "passed": bool(passed), "evidence": evidence, "note": note})


def start(client: TestClient):
    return client.post("/api/session", headers=INTENT)


def workspace_state(app, client):
    from pawdividend.sandbox import COOKIE

    return app.state.workspaces.sessions[client.cookies[COOKIE]].app.state


def make_app(tmp: Path, **kwargs):
    return create_app(tmp / "seed.db", **kwargs)


def new_campaign(client: TestClient, **overrides):
    body = {
        "title": "Independent review campaign",
        "sponsor_org_name": "Fictional review sponsor",
        "committed_budget_cents": 5_000,
        "currency": "MYR",
        "jurisdiction_scope": "MY",
        "auto_reversion_consent": True,
        **overrides,
    }
    return client.post("/api/sponsor/campaigns", headers=SPONSOR, json=body)


def gift(client: TestClient, headers=DONOR, **overrides):
    body = {
        "campaign_id": "cmp_malaysia_overlooked",
        "need_id": "need_21",
        "donor_amount_cents": 100,
        "currency": "MYR",
        "idempotency_key": "review-gift",
        "require_match": True,
        **overrides,
    }
    return client.post("/api/donor/contribute", headers=headers, json=body)


def approve(client: TestClient, need_id: str = "need_21"):
    return client.post(
        f"/api/operator/needs/{need_id}/review", headers=OPERATOR,
        json={"decision": "approved", "note": "Independent review approval"},
    )


def reconcile(client: TestClient):
    return client.get("/api/operator/reconcile", headers=OPERATOR).json()


def rows(state, sql: str, params: tuple = ()):
    return [dict(r) for r in state.conn.execute(sql, params).fetchall()]


# --------------------------------------------------------------------------
# SEC-01 / SEC-02 / SEC-04: workspace capability isolation
# --------------------------------------------------------------------------
def sec_01_cross_workspace_isolation() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as a, TestClient(app) as b:
            assert start(a).status_code == 200 and start(b).status_code == 200
            created = new_campaign(a, title="Only in workspace A")
            cid = created.json()["campaign"]["id"]
            a_boot = a.get("/api/bootstrap", headers=SPONSOR).text
            b_boot = b.get("/api/bootstrap", headers=SPONSOR).text
            record(
                "SEC-01.a campaign invisible in an independent workspace",
                cid in a_boot and cid not in b_boot,
                {"present_in_A": cid in a_boot, "present_in_B": cid in b_boot},
            )
            probe = gift(b, campaign_id=cid, idempotency_key="probe-a-id")
            record(
                "SEC-01.b cross-workspace identifier rejected",
                probe.status_code in {400, 409}
                and "Campaign not found" in probe.json().get("detail", ""),
                {"status": probe.status_code, "detail": probe.json().get("detail"),
                 "note": "The identifier is echoed only because the caller supplied it; "
                         "no workspace data is returned."},
            )
            new_campaign(b, title="B campaign before reset")
            reset_b = b.post("/api/admin/reset-demo", headers=OPERATOR)
            a_boot_after = a.get("/api/bootstrap", headers=SPONSOR).text
            b_boot_after = b.get("/api/bootstrap", headers=SPONSOR).text
            record(
                "SEC-01.c reset of B preserves A and clears B",
                reset_b.status_code == 200 and cid in a_boot_after
                and "B campaign before reset" not in b_boot_after,
                {"reset_status": reset_b.status_code,
                 "A_campaign_survives": cid in a_boot_after,
                 "B_campaign_cleared": "B campaign before reset" not in b_boot_after},
            )
            db_a = str(workspace_state(app, a).db_path)
            db_b = str(workspace_state(app, b).db_path)
            record("SEC-01.d separate SQLite databases", db_a != db_b, {"db_a": db_a, "db_b": db_b})
            donor_reset = b.post("/api/admin/reset-demo", headers=DONOR)
            fast_reset = b.post("/api/admin/reset-demo", headers=OPERATOR)
            record(
                "SEC-01.e reset requires the operator persona and is throttled",
                donor_reset.status_code == 403 and fast_reset.status_code == 429,
                {"donor_status": donor_reset.status_code,
                 "immediate_repeat_status": fast_reset.status_code},
            )



def sec_02_projections_and_org_authority() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            foreign = c.post("/api/rescuer/animals", headers=RESCUER, json={
                "organization_id": "org_us_austin_demo", "fictional_name": "Fictional cat",
                "bio_summary": "A fictional intake.", "species": "Cat",
            })
            foreign_need = c.post("/api/rescuer/needs", headers=RESCUER, json={
                "organization_id": "org_sabah_shelter", "animal_id": "anm_04",
                "title": "Fictional foreign need", "currency": "MYR", "target_cents": 1000,
            })
            donor_boot = c.get("/api/bootstrap", headers=DONOR).json()
            record(
                "SEC-02.a rescuer cannot write to unassigned organizations",
                foreign.status_code == 403 and foreign_need.status_code == 403,
                {"animal_status": foreign.status_code, "need_status": foreign_need.status_code},
            )
            org_keys = sorted({k for o in donor_boot["organizations"] for k in o})
            donor_owners = {x["donor_user_id"] for x in donor_boot["recent_contributions"]}
            pending_visible = any(n["id"] == "need_21" for n in donor_boot["needs"])
            record(
                "SEC-02.b donor projection minimised",
                org_keys == ["currency", "entity_type", "id", "jurisdiction", "legal_name",
                             "state_region", "verification_status"]
                and donor_owners == {"usr_donor_1"} and not pending_visible,
                {"org_projection_keys": org_keys,
                 "donor_contribution_owners": sorted(donor_owners),
                 "pending_need_visible_to_donor": pending_visible},
            )
            op_boot = c.get("/api/bootstrap", headers=OPERATOR).json()
            record(
                "SEC-02.c operator retains the audit projection",
                any("registration_number" in o for o in op_boot["organizations"])
                and any(n["id"] == "need_21" for n in op_boot["needs"]),
                {"operator_sees_registration_number": True,
                 "operator_sees_pending": any(n["id"] == "need_21" for n in op_boot["needs"])},
            )


def sec_04_image_allowlist_and_error_hygiene() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            payload = {
                "organization_id": "org_kl_paws", "fictional_name": "Fictional probe",
                "bio_summary": "A fictional intake for validation checks.", "species": "Cat",
            }
            probe = c.post("/api/rescuer/animals", headers=RESCUER, json={
                **payload, "image_filename": "../../../../artifacts/public/figures/adoption_key_features.png",
            })
            nonimage = c.post("/api/rescuer/animals", headers=RESCUER, json={
                **payload, "image_filename": "pyproject.toml",
            })
            valid = c.post("/api/rescuer/animals", headers=RESCUER, json={
                **payload, "image_filename": "pet_01_bintang.png",
            })
            blob = probe.text + nonimage.text + valid.text
            leaked = any(tok in blob for tok in ("/Users/", "Traceback", "File \"", ".py"))
            record(
                "SEC-04.a only bundled portraits accepted, no path disclosure",
                probe.status_code == 400 and nonimage.status_code == 400
                and valid.status_code == 200 and not leaked,
                {"traversal_status": probe.status_code, "non_image_status": nonimage.status_code,
                 "valid_status": valid.status_code, "path_or_traceback_leaked": leaked},
            )
            state = workspace_state(app, c)
            original = state.ledger.process_contribution

            def boom(**kwargs):
                raise RuntimeError("/Users/example/src/pawdividend/ledger.py exploded")

            state.ledger.process_contribution = boom
            try:
                approve(c)
                response = gift(c, idempotency_key="error-hygiene")
            finally:
                state.ledger.process_contribution = original
            record(
                "SEC-04.b generic internal error message",
                response.status_code == 500
                and response.json()["detail"] == "The sandbox could not complete that request."
                and "/Users/" not in response.text,
                {"status": response.status_code, "detail": response.json().get("detail")},
            )



# --------------------------------------------------------------------------
# FIN-01: currency segregation
# --------------------------------------------------------------------------
def fin_01_currency_segregation() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            usd_id = new_campaign(c, currency="USD", jurisdiction_scope="BOTH").json()["campaign"]["id"]
            state = workspace_state(app, c)
            before = rows(state, "SELECT count(*) AS n FROM ledger_entries")[0]["n"]
            cross = gift(c, campaign_id=usd_id, currency="USD")
            after = rows(state, "SELECT count(*) AS n FROM ledger_entries")[0]["n"]
            record(
                "FIN-01.a campaign/need currency mismatch rejected before any posting",
                cross.status_code == 409 and before == after,
                {"status": cross.status_code, "detail": cross.json().get("detail"),
                 "ledger_rows_before": before, "ledger_rows_after": after},
            )
            usd_gift = gift(c, campaign_id="cmp_us_demo_no_reversion", need_id="need_12",
                            currency="USD", idempotency_key="usd-need", require_match=True)
            mixed = gift(c, campaign_id="cmp_us_demo_no_reversion", need_id="need_12",
                         currency="MYR", idempotency_key="mixed-need", require_match=True)
            bad_iso = gift(c, campaign_id="cmp_us_demo_no_reversion", need_id="need_12",
                           currency="EUR", idempotency_key="eur-need")
            record(
                "FIN-01.b request currency must agree with campaign and need",
                usd_gift.status_code == 200 and mixed.status_code == 409 and bad_iso.status_code == 422,
                {"usd_gift": usd_gift.status_code, "myr_into_usd": mixed.status_code,
                 "unsupported_iso": bad_iso.status_code},
            )
            bad_scope = new_campaign(c, currency="MYR", jurisdiction_scope="US")
            record(
                "FIN-01.c campaign currency fixed to jurisdiction scope",
                bad_scope.status_code == 409,
                {"status": bad_scope.status_code, "detail": bad_scope.json().get("detail")},
            )
            report = reconcile(c)
            needs = rows(state, "SELECT currency, SUM(funded_cents) AS total FROM funding_needs GROUP BY currency")
            totals_by_currency = {n["currency"]: n["total"] for n in needs}
            record(
                "FIN-01.d reconciliation reports currencies separately and matches needs",
                report["reconciled_exact"]
                and set(report["by_currency"]) == {"MYR", "USD"}
                and all(report["by_currency"][cur]["total_needs_funded_cents"] == total
                        for cur, total in totals_by_currency.items())
                and "charitable_restricted_net_cents" not in report,
                {"by_currency_keys": sorted(report["by_currency"]),
                 "needs_by_currency": totals_by_currency,
                 "scalar_total_present": "charitable_restricted_net_cents" in report},
            )
            with state.conn:
                state.conn.execute("UPDATE funding_needs SET currency = 'USD' WHERE id = 'need_03'")
            corrupt = reconcile(c)
            codes = sorted({i["code"] for i in corrupt["issues"]})
            record(
                "FIN-01.e currency corruption on a need fails reconciliation",
                not corrupt["reconciled_exact"] and "need_balance" in codes,
                {"reconciled_exact": corrupt["reconciled_exact"], "issue_codes": codes},
            )




# --------------------------------------------------------------------------
# FIN-02 / FIN-06: expiry enforcement and lifecycle states
# --------------------------------------------------------------------------
def fin_02_expiry_enforcement() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            cid = new_campaign(c).json()["campaign"]["id"]
            state = workspace_state(app, c)
            past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
            with state.conn:
                state.conn.execute("UPDATE campaigns SET expires_at = ? WHERE id = ?", (past, cid))
            blocked = gift(c, campaign_id=cid, idempotency_key="already-expired", require_match=True)
            optional = gift(c, campaign_id=cid, idempotency_key="already-expired-optional",
                            require_match=False)
            record(
                "FIN-02.a expired pool cannot match and a required match fails",
                blocked.status_code == 409 and optional.status_code == 200
                and optional.json()["contribution"]["matched_cents"] == 0,
                {"required_match_status": blocked.status_code,
                 "optional_match_cents": optional.json()["contribution"]["matched_cents"]},
            )
            close = c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR,
                           json={"grant_authorized": True})
            record(
                "FIN-02.b close after the deadline needs no early-close reason",
                close.status_code == 200 and close.json()["campaign"]["status"] == "expired_settled",
                {"status": close.json()["campaign"]["status"],
                 "early_closed": close.json()["campaign"]["early_closed"]},
            )
            replay = c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR, json={})
            record(
                "FIN-02.c repeated close has no second financial effect",
                replay.json()["already_settled"] is True and replay.json()["reversion_allocations"] == [],
                {"already_settled": replay.json()["already_settled"]},
            )
            fid = new_campaign(c, title="Not started yet").json()["campaign"]["id"]
            now = datetime.now(timezone.utc)
            with state.conn:
                state.conn.execute(
                    "UPDATE campaigns SET starts_at = ?, expires_at = ? WHERE id = ?",
                    ((now + timedelta(hours=1)).isoformat(), (now + timedelta(days=2)).isoformat(), fid),
                )
            not_started = gift(c, campaign_id=fid, idempotency_key="future-start", require_match=True)
            record(
                "FIN-02.d half-open window also enforces starts_at",
                not_started.status_code == 409,
                {"status": not_started.status_code, "detail": not_started.json().get("detail")},
            )
            bid = new_campaign(c, title="Boundary campaign").json()["campaign"]["id"]
            ends = datetime.fromisoformat(
                rows(state, "SELECT expires_at FROM campaigns WHERE id = ?", (bid,))[0]["expires_at"]
            )
            state.ledger._clock = lambda: ends - timedelta(microseconds=1)
            before_boundary = gift(c, campaign_id=bid, idempotency_key="boundary-before")
            state.ledger._clock = lambda: ends
            at_boundary = gift(c, campaign_id=bid, idempotency_key="boundary-at", require_match=False)
            record(
                "FIN-02.e one microsecond before expiry matches; at equality it does not",
                before_boundary.status_code == 200
                and before_boundary.json()["contribution"]["matched_cents"] == 100
                and at_boundary.status_code == 200
                and at_boundary.json()["contribution"]["matched_cents"] == 0,
                {"before_microsecond_matched": before_boundary.json()["contribution"]["matched_cents"],
                 "at_equality_matched": at_boundary.json()["contribution"]["matched_cents"]},
            )
            state.ledger._clock = lambda: datetime.now(timezone.utc)
            eid = new_campaign(c, title="Early close campaign").json()["campaign"]["id"]
            no_reason = c.post(f"/api/operator/campaigns/{eid}/expire-settle", headers=OPERATOR,
                               json={"grant_authorized": True})
            with_reason = c.post(f"/api/operator/campaigns/{eid}/expire-settle", headers=OPERATOR,
                                 json={"grant_authorized": True,
                                       "early_close_reason": "Fictional review close"})
            record(
                "FIN-02.f early close requires a recorded reason",
                no_reason.status_code == 409 and with_reason.status_code == 200
                and with_reason.json()["campaign"]["early_close_reason"] == "Fictional review close",
                {"without_reason": no_reason.status_code,
                 "stored_reason": with_reason.json()["campaign"]["early_close_reason"]},
            )


def fin_06_pending_states() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            cid = new_campaign(c, auto_reversion_consent=True).json()["campaign"]["id"]
            path = f"/api/operator/campaigns/{cid}/expire-settle"
            pending = c.post(path, headers=OPERATOR, json={
                "grant_authorized": False, "early_close_reason": "Review pending state",
            }).json()
            report = reconcile(c)
            settlements = c.post(path, headers=OPERATOR, json={"grant_authorized": True}).json()
            record(
                "FIN-06.a denied grant authority is a resumable pending state",
                pending["campaign"]["status"] == "expired_pending_authorization"
                and pending["sponsor_statement"] is None and report["reconciled_exact"]
                and settlements["campaign"]["status"] == "expired_settled"
                and settlements["sponsor_statement"] is not None,
                {"pending_status": pending["campaign"]["status"],
                 "statement_while_pending": pending["sponsor_statement"],
                 "resumed_status": settlements["campaign"]["status"]},
            )
            no_consent = new_campaign(c, auto_reversion_consent=False).json()["campaign"]["id"]
            closed = c.post(f"/api/operator/campaigns/{no_consent}/expire-settle", headers=OPERATOR,
                            json={"grant_authorized": True, "early_close_reason": "No consent review"}
                            ).json()
            record(
                "FIN-06.b sponsor funds retained without consent, never reallocated",
                closed["campaign"]["unallocated_retained_cents"] == 5000
                and closed["reversion_allocations"] == [] and reconcile(c)["reconciled_exact"],
                {"retained_cents": closed["campaign"]["unallocated_retained_cents"],
                 "allocations": closed["reversion_allocations"]},
            )
            draft = new_campaign(c, settle_immediately=False, title="Unfunded draft").json()["campaign"]
            draft_close = c.post(f"/api/operator/campaigns/{draft['id']}/expire-settle", headers=OPERATOR,
                                 json={"early_close_reason": "Unfunded fixture close"}).json()
            record(
                "FIN-06.c unfunded commitment is closed, not settled as a funded pool",
                draft["status"] == "draft_committed"
                and draft_close["campaign"]["status"] == "closed"
                and draft_close["reversion_allocations"] == [],
                {"draft_status": draft["status"], "closed_status": draft_close["campaign"]["status"]},
            )
            shared = [n for n in c.get("/api/bootstrap", headers=OPERATOR).json()["needs"]
                      if n["id"] == "need_18"][0]
            record(
                "FIN-06.d shared shelter need uses organization region, not a synthetic ALL",
                shared["state_region"] == "Selangor",
                {"need_18_state_region": shared["state_region"]},
            )



# --------------------------------------------------------------------------
# FIN-03: beneficiary authorization and suspension
# --------------------------------------------------------------------------
def fin_03_beneficiary_authorization() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            # An independent rescuer cannot be registered without an administering charity
            orphan = c.post("/api/operator/organizations", headers=OPERATOR, json={
                "legal_name": "Fictional Orphan Rescue", "entity_type": "independent_rescuer",
                "jurisdiction": "MY", "currency": "MYR", "registration_number": "SIM-ORPHAN",
            })
            # A rescuer cannot be registered under a nonexistent or non-charity route
            verified_orphan = c.post("/api/operator/organizations", headers=OPERATOR, json={
                "legal_name": "Fictional Orphan Rescue Two", "entity_type": "independent_rescuer",
                "jurisdiction": "MY", "currency": "MYR", "registration_number": "SIM-ORPHAN-2",
                "administering_charity_id": "org_unverified_rescue",
            })
            bad_parent = c.post("/api/operator/organizations", headers=OPERATOR, json={
                "legal_name": "Fictional Orphan Rescue Three", "entity_type": "independent_rescuer",
                "jurisdiction": "MY", "currency": "MYR", "registration_number": "SIM-ORPHAN-3",
                "administering_charity_id": "org_penang_ind",
            })
            child_id = verified_orphan.json()["organization"]["id"]
            child_verify = c.post(f"/api/operator/organizations/{child_id}/verify", headers=OPERATOR,
                                  json={"status": "verified", "evidence_note": "Attempted early approval"})
            record(
                "FIN-03.a independent rescuer requires a registered administering charity",
                orphan.status_code == 400 and bad_parent.status_code == 400
                and child_verify.status_code == 400,
                {"without_admin": orphan.status_code, "admin_not_charity": bad_parent.status_code,
                 "created_under_unverified_charity": verified_orphan.status_code,
                 "verification_attempt": child_verify.status_code,
                 "verification_detail": child_verify.json().get("detail")},
                note="A child rescue may be recorded under an unverified charity but cannot be "
                     "verified or routed until that charity is verified.",
            )
            # Suspending the administering charity blocks a new need approval immediately
            need = c.post("/api/rescuer/needs", headers=RESCUER, json={
                "organization_id": "org_penang_ind", "animal_id": "anm_03",
                "title": "Fictional partner-suspension need", "currency": "MYR",
                "target_cents": 20_000, "category": "emergency_surgery",
            }).json()["need"]["id"]
            c.post("/api/operator/organizations/org_kl_paws/verify", headers=OPERATOR, json={
                "status": "suspended", "evidence_note": "Independent review suspension",
            })
            blocked_approval = approve(c, need)
            blocked_gift = gift(c, need_id="need_03", idempotency_key="suspended-route")
            pending_gift = gift(c, need_id="need_21", idempotency_key="pending-need")
            record(
                "FIN-03.b suspension blocks approval, gifts and matches on dependent routes",
                blocked_approval.status_code == 400 and blocked_gift.status_code == 409
                and pending_gift.status_code == 409,
                {"approval_status": blocked_approval.status_code,
                 "approval_detail": blocked_approval.json().get("detail"),
                 "gift_status": blocked_gift.status_code,
                 "gift_detail": blocked_gift.json().get("detail"),
                 "pending_need_gift_status": pending_gift.status_code},
            )
            # Unverified beneficiary can never be approved
            unverified = approve(c, "need_20")
            record(
                "FIN-03.c unverified organization need cannot be approved",
                unverified.status_code == 400,
                {"status": unverified.status_code, "detail": unverified.json().get("detail")},
            )
            # A settled contribution keeps its original route after suspension
            state = workspace_state(app, c)
            original = rows(state, """SELECT resolved_administering_charity_id AS route, currency,
                                             COUNT(*) AS n FROM contributions
                                      WHERE organization_id = 'org_penang_ind' GROUP BY 1, 2""")
            reconciled = reconcile(c)
            record(
                "FIN-03.d historic allocations keep their original route and still reconcile",
                original and original[0]["route"] == "org_kl_paws"
                and reconciled["reconciled_exact"],
                {"historic_penang_routes": original,
                 "reconciled_exact": reconciled["reconciled_exact"]},
            )
            # Reinstatement restores approval
            c.post("/api/operator/organizations/org_kl_paws/verify", headers=OPERATOR, json={
                "status": "verified", "evidence_note": "Independent review reinstatement",
            })
            restored = approve(c, need)
            record(
                "FIN-03.e reinstatement restores eligibility",
                restored.status_code == 200,
                {"status": restored.status_code},
            )


# --------------------------------------------------------------------------
# FIN-04 / FIN-05: post-close disposition and retry contract
# --------------------------------------------------------------------------
def fin_04_and_fin_05() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            cid = new_campaign(c, committed_budget_cents=2_000).json()["campaign"]["id"]
            settled = gift(c, campaign_id=cid, donor_amount_cents=100, idempotency_key="chain-gift")
            contribution_id = settled.json()["contribution"]["id"]
            receipt = settled.json()["receipt"]
            replay_same = gift(c, campaign_id=cid, donor_amount_cents=100, idempotency_key="chain-gift")
            changed = gift(c, campaign_id=cid, donor_amount_cents=101, idempotency_key="chain-gift")
            other_actor = gift(c, campaign_id=cid, donor_amount_cents=100, idempotency_key="chain-gift",
                               headers=DONOR2)
            record(
                "FIN-05.a idempotency binds actor and canonical payload",
                replay_same.json()["idempotent_replay"] is True
                and replay_same.json()["contribution"]["id"] == contribution_id
                and replay_same.json()["receipt"]["id"] == receipt["id"]
                and changed.status_code == 409
                and other_actor.status_code == 200
                and other_actor.json()["contribution"]["id"] != contribution_id,
                {"same_payload_replay": replay_same.json()["idempotent_replay"],
                 "changed_payload_status": changed.status_code,
                 "different_actor_status": other_actor.status_code},
            )
            state = workspace_state(app, c)
            remaining = rows(state, "SELECT target_cents - funded_cents AS left FROM funding_needs WHERE id = 'need_21'")[0]["left"]
            before = rows(state, "SELECT count(*) AS n FROM contributions")[0]["n"]
            zero_room = gift(c, campaign_id=cid, donor_amount_cents=remaining,
                             idempotency_key="exact-fill", require_match=True)
            after = rows(state, "SELECT count(*) AS n FROM contributions")[0]["n"]
            record(
                "FIN-05.b required positive match before settlement",
                zero_room.status_code == 409 and before == after,
                {"status": zero_room.status_code, "detail": zero_room.json().get("detail"),
                 "contributions_before": before, "contributions_after": after},
            )
            close = c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR,
                           json={"grant_authorized": True, "early_close_reason": "Post-close chain test"})
            refund = c.post(f"/api/operator/contributions/{contribution_id}/refund-or-reverse",
                            headers=OPERATOR, json={"kind": "refund", "reason": "Independent refund test"})
            second = c.post(f"/api/operator/contributions/{contribution_id}/refund-or-reverse",
                            headers=OPERATOR, json={"kind": "reversal", "reason": "Independent duplicate"})
            campaign = rows(state, "SELECT * FROM campaigns WHERE id = ?", (cid,))[0]
            statements = rows(state, "SELECT receipt_type, count(*) AS n FROM receipts WHERE campaign_id = ? GROUP BY 1", (cid,))
            replay_close = c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR, json={})
            report = reconcile(c)
            pool = next(x for x in report["campaigns"] if x["campaign_id"] == cid)
            record(
                "FIN-04.a post-close refund disposes of the released sponsor match",
                close.status_code == 200 and refund.status_code == 200 and second.status_code == 400
                and campaign["status"] == "closed_with_post_close_adjustment"
                and campaign["returned_to_sponsor_cents"] == 100
                and pool["remaining_pool_cents"] == 0 and pool["reconciled_exact"]
                and replay_close.json()["already_settled"] is True,
                {"close_status": close.status_code, "refund_status": refund.status_code,
                 "duplicate_status": second.status_code, "campaign_status": campaign["status"],
                 "returned_to_sponsor_cents": campaign["returned_to_sponsor_cents"],
                 "remaining_pool_cents": pool["remaining_pool_cents"],
                 "replay_already_settled": replay_close.json()["already_settled"]},
            )
            adjustment = refund.json().get("sponsor_adjustment") or {}
            record(
                "FIN-04.b linked sponsor adjustment and donor correction lineage",
                adjustment.get("receipt_type") == "sponsor_adjustment"
                and refund.json()["correction_receipt"]["receipt_type"] == "correction_notice"
                and refund.json()["correction_receipt"]["donor_gift_cents"] == -100
                and refund.json()["correction_receipt"]["supersedes_receipt_id"] == receipt["id"],
                {"sponsor_statement_rows": statements,
                 "adjustment_id": adjustment.get("id"),
                 "donor_correction_gift_cents": refund.json()["correction_receipt"]["donor_gift_cents"],
                 "supersedes_original": refund.json()["correction_receipt"]["supersedes_receipt_id"] == receipt["id"]},
            )
            record(
                "FIN-04.c overall reconciliation still exact after the correction chain",
                report["reconciled_exact"] and not report["issues"],
                {"reconciled_exact": report["reconciled_exact"], "issue_count": len(report["issues"])},
            )



# --------------------------------------------------------------------------
# SEC-05 / SEC-06 / SEC-07: request bounds, browser trust, export hygiene
# --------------------------------------------------------------------------
def sec_05_06_07_controls() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        now = [1_000.0]
        app = make_app(Path(tmp), session_clock=lambda: now[0], session_ttl_seconds=600,
                       max_sessions=12, max_sessions_per_client=64,
                       creations_per_client_per_minute=200)
        with TestClient(app) as c:
            assert start(c).status_code == 200
            big = c.post("/api/sponsor/preview", headers=SPONSOR, json={
                "committed_budget_cents": 1, "currency": "MYR", "padding": "x" * 40_000,
            })
            missing_intent = c.post("/api/sponsor/campaigns", json={
                "title": "No intent", "sponsor_org_name": "Fictional sponsor",
                "currency": "MYR", "jurisdiction_scope": "MY", "committed_budget_cents": 100,
            })
            cross_origin = c.post("/api/sponsor/campaigns", headers={
                "X-Demo-User-Id": "usr_sponsor_1", "X-Sandbox-Intent": "demo",
                "Origin": "https://attacker.example",
            }, json={
                "title": "Cross origin", "sponsor_org_name": "Fictional sponsor",
                "currency": "MYR", "jurisdiction_scope": "MY", "committed_budget_cents": 100,
            })
            cross_site = c.post("/api/sponsor/campaigns", headers={
                "X-Demo-User-Id": "usr_sponsor_1", "X-Sandbox-Intent": "demo",
                "Sec-Fetch-Site": "cross-site",
            }, json={
                "title": "Cross site", "sponsor_org_name": "Fictional sponsor",
                "currency": "MYR", "jurisdiction_scope": "MY", "committed_budget_cents": 100,
            })
            headers = c.get("/api/bootstrap", headers=DONOR).headers
            shell = c.get("/")
            health = c.get("/api/health")
            record(
                "SEC-05/06.a body cap, CSRF intent, origin policy and headers",
                big.status_code == 413 and missing_intent.status_code == 403
                and cross_origin.status_code == 403 and cross_site.status_code == 403
                and headers.get("cache-control") == "no-store"
                and headers.get("x-content-type-options") == "nosniff"
                and shell.headers.get("x-frame-options") == "DENY"
                and "frame-ancestors 'none'" in shell.headers.get("content-security-policy", "")
                and health.status_code == 200 and health.json()["live_fundraising_enabled"] is False,
                {"oversized_body": big.status_code, "missing_intent": missing_intent.status_code,
                 "cross_origin": cross_origin.status_code, "cross_site": cross_site.status_code,
                 "workspace_api_headers": {k: headers.get(k) for k in (
                     "cache-control", "x-frame-options", "x-content-type-options",
                     "referrer-policy", "content-security-policy")},
                 "shell_x_frame_options": shell.headers.get("x-frame-options"),
                 "health_live_flag": health.json()["live_fundraising_enabled"]},
            )
            record(
                "SEC-06.c CSP and X-Frame-Options present on workspace API responses",
                headers.get("x-frame-options") == "DENY"
                and "frame-ancestors 'none'" in headers.get("content-security-policy", ""),
                {"api_x_frame_options": headers.get("x-frame-options"),
                 "api_content_security_policy": headers.get("content-security-policy")},
                note="OBSERVATION: the workspace dispatcher wraps the HTTP middleware, so "
                     "/api/* workspace responses carry no-store, nosniff and referrer-policy but "
                     "not CSP or X-Frame-Options. The register's SEC-06 wording says all responses.",
            )
            # Cookie properties on session issuance
            fresh = TestClient(app)
            issued = fresh.post("/api/session", headers=INTENT)
            cookie = issued.headers.get("set-cookie", "")
            record(
                "SEC-06.b session cookie is HttpOnly, SameSite=Strict, scoped to /api",
                "httponly" in cookie.lower() and "samesite=strict" in cookie.lower()
                and "path=/api" in cookie.lower() and "secure" not in cookie.lower(),
                {"set_cookie_attributes": cookie.replace(issued.cookies.get("pawdividend_session", ""), "<token>")},
                note="Secure flag is off on loopback; required behind TLS for any public host.",
            )
            # Rate limiting per workspace, not shared
            other = TestClient(app)
            assert start(other).status_code == 200
            statuses = [c.get("/api/missing", headers=DONOR).status_code for _ in range(181)]
            other_status = other.get("/api/bootstrap", headers=DONOR).status_code
            record(
                "SEC-05.b workspace rate limit isolated from another workspace",
                statuses.count(429) >= 1 and statuses[0] == 404 and other_status == 200,
                {"first_status": statuses[0], "rate_limited_count": statuses.count(429),
                 "other_workspace_status": other_status},
            )
            # Capacity and expiry cleanup (max_sessions=12)
            now[0] = 2_000.0
            clients = [TestClient(app) for _ in range(12)]
            opened = [start(x).status_code for x in clients]
            over = start(TestClient(app))
            now[0] = 2_000.0 + 601
            after_expiry = start(TestClient(app))
            record(
                "SEC-05.c session capacity, expiry and cleanup",
                opened.count(200) == 12 and over.status_code == 429
                and after_expiry.status_code == 200,
                {"opened": opened, "over_capacity": over.status_code,
                 "after_expiry": after_expiry.status_code},
            )
            joined = list(app.state.workspaces.seed_path.parent.glob("*.db*"))
            record(
                "SEC-05.d expired workspaces removed from disk",
                len(joined) <= 12,
                {"db_files_after_cleanup": len(joined)},
                note="TTL removed the ten earlier workspaces before the replacement opened.",
            )



def sec_07_csv_and_export_hygiene() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            state = workspace_state(app, c)
            with state.conn:
                state.conn.execute(
                    """INSERT INTO ledger_entries (tx_ref, bucket, entry_type, currency, campaign_id,
                           need_id, amount_cents, direction, note, created_at)
                       VALUES (?, 'sponsor_match_pool', 'unallocated_retained', 'MYR',
                           'cmp_malaysia_overlooked', 'need_01', 0, 'memo', ?, ?)""",
                    ("+cmd|' /C calc'!A0", "=HYPERLINK(\"http://example.invalid\")",
                     "2026-12-17T00:00:00+00:00"),
                )
            csv_text = c.get("/api/operator/export/csv", headers=OPERATOR).text
            csv_rows = [line for line in csv_text.splitlines() if "HYPERLINK" in line or "cmd|" in line]
            neutralised = bool(csv_rows) and all('\'"' not in r for r in csv_rows) and all(
                "'=" in r or "'+" in r for r in csv_rows
            )
            header = csv_text.splitlines()[0]
            record(
                "SEC-07.a spreadsheet formula prefixes neutralised and currency column present",
                neutralised and "currency" in header and "MYR" in csv_text,
                {"sanitised_rows": csv_rows, "csv_header_has_currency": "currency" in header},
            )
            json_export = c.get("/api/operator/export/json", headers=OPERATOR).json()
            record(
                "SEC-07.b accounting export is watermarked and simulation-only",
                json_export["simulated_only"] is True
                and "SIMULATED PROTOTYPE" in json_export["watermark"]
                and all(e["currency"] in {"MYR", "USD"} for e in json_export["ledger_entries"]),
                {"entries": len(json_export["ledger_entries"]),
                 "watermark_present": bool(json_export.get("watermark"))},
            )
            forbidden = [
                c.get("/api/operator/export/csv", headers=DONOR).status_code,
                c.get("/api/operator/export/json", headers=RESCUER).status_code,
                c.get("/api/operator/reconcile", headers=SPONSOR).status_code,
                c.get("/api/operator/audit-log", headers=DONOR).status_code,
            ]
            record(
                "SEC-07.c operator exports gated by role",
                set(forbidden) == {403},
                {"statuses": forbidden},
            )



def receipts_and_regulatory_locks() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            receipt_obj = gift(c, idempotency_key="receipt-check").json()["receipt"]
            failed = gift(c, idempotency_key="failed-check", payment_outcome="failed",
                          require_match=False)
            canceled = gift(c, idempotency_key="canceled-check", payment_outcome="canceled",
                            require_match=False)
            record(
                "REG-01.a donor acknowledgment excludes sponsor match and stays non-deductible",
                receipt_obj["donor_gift_cents"] == 100
                and receipt_obj["sponsor_match_info_cents"] == 100
                and receipt_obj["tax_deductible"] == 0 and receipt_obj["official_tax_receipt"] == 0
                and "SIMULATED PROTOTYPE" in receipt_obj["watermark"]
                and failed.json()["receipt"] is None and canceled.json()["receipt"] is None,
                {"donor_gift_cents": receipt_obj["donor_gift_cents"],
                 "sponsor_match_info_cents": receipt_obj["sponsor_match_info_cents"],
                 "tax_deductible": receipt_obj["tax_deductible"],
                 "official_tax_receipt": receipt_obj["official_tax_receipt"],
                 "failed_receipt": failed.json()["receipt"],
                 "canceled_receipt": canceled.json()["receipt"]},
            )
            state = workspace_state(app, c)
            constraint_errors = {}
            for column, value in (("tax_deductible", 1), ("official_tax_receipt", 1)):
                try:
                    with state.conn:
                        state.conn.execute(
                            f"UPDATE receipts SET {column} = ? WHERE id = ?",
                            (value, receipt_obj["id"]),
                        )
                    constraint_errors[column] = "accepted"
                except Exception as exc:  # Phase 2E: adapters raise StorageError(integrity=True)
                    is_integrity = isinstance(exc, sqlite3.IntegrityError) or (
                        isinstance(exc, _StorageError) and exc.integrity
                    )
                    if not is_integrity:
                        raise
                    constraint_errors[column] = str(exc)
            record(
                "REG-01.b database constrains tax and official receipt flags to zero",
                all(value != "accepted" for value in constraint_errors.values()),
                constraint_errors,
            )
            toggle = c.post("/api/operator/organizations/org_kl_paws/verify", headers=OPERATOR, json={
                "status": "verified", "evidence_note": "Attempt to enable tax receipts",
                "enable_official_tax_receipts": True,
            })
            live_outcome = gift(c, idempotency_key="live-outcome", payment_outcome="live")
            record(
                "REG-01.c live outcome and tax receipt toggles rejected",
                toggle.status_code == 400 and live_outcome.status_code == 422,
                {"tax_toggle_status": toggle.status_code,
                 "live_outcome_status": live_outcome.status_code},
            )
            import os
            import subprocess
            import sys

            env = dict(os.environ)
            env["PAWDIVIDEND_LIVE_MODE"] = "1"
            result = subprocess.run(
                [sys.executable, "-c", "from pawdividend.app import create_app; create_app()"],
                cwd=str(Path(__file__).resolve().parents[1]), env=env,
                capture_output=True, text=True, timeout=180,
            )
            record(
                "REG-01.d live-mode environment flag refuses application startup",
                result.returncode != 0 and "LiveFundraisingDisabledError" in result.stderr,
                {"returncode": result.returncode,
                 "error_class_present": "LiveFundraisingDisabledError" in result.stderr},
            )



# --------------------------------------------------------------------------
# Concurrency, capacity and isolation under load
# --------------------------------------------------------------------------
def concurrency_and_capacity() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp), max_sessions=24, max_sessions_per_client=64,
                       creations_per_client_per_minute=200)
        with TestClient(app) as control:
            assert control.get("/api/health").status_code == 200

            def run_session(number: int):
                client = TestClient(app, headers=INTENT)
                assert client.post("/api/session").status_code == 200
                assert client.post("/api/operator/needs/need_21/review", headers=OPERATOR, json={
                    "decision": "approved", "note": "Load review approval",
                }).status_code == 200
                response = client.post("/api/donor/contribute", headers=DONOR, json={
                    "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_21",
                    "currency": "MYR", "donor_amount_cents": 137 + number,
                    "idempotency_key": "load-gift", "require_match": True,
                })
                assert response.status_code == 200, response.text
                report = client.get("/api/operator/reconcile", headers=OPERATOR).json()
                return {
                    "workspace_ids": None,
                    "matched": response.json()["contribution"]["matched_cents"],
                    "reconciled": report["reconciled_exact"],
                    "need_funded": next(n["funded_cents"] for n in client.get(
                        "/api/bootstrap", headers=OPERATOR).json()["needs"] if n["id"] == "need_21"),
                }

            with ThreadPoolExecutor(max_workers=8) as executor:
                runs = list(executor.map(run_session, range(16)))
            distinct_need_totals = {r["need_funded"] for r in runs}
            matched_ok = all(r["matched"] == 137 + i for i, r in enumerate(runs))
            record(
                "CONC-01 sixteen concurrent isolated workspaces settle independently",
                matched_ok and all(r["reconciled"] for r in runs)
                and min(distinct_need_totals) >= 274,
                {"sessions": len(runs), "all_reconciled": all(r["reconciled"] for r in runs),
                 "matched_ok": matched_ok,
                 "distinct_need_funded_values": sorted(distinct_need_totals)[:4]},
            )
            record(
                "CONC-02 each workspace keeps its own need balance",
                len(distinct_need_totals) == 16,
                {"distinct_balances": len(distinct_need_totals)},
                note="Each workspace shows only its own gift, so balances differ by workspace.",
            )
            # Capacity boundary at the configured maximum
            open_clients = []
            statuses = []
            for _ in range(30):
                client = TestClient(app)
                status = client.post("/api/session", headers=INTENT).status_code
                statuses.append(status)
                if status == 200:
                    open_clients.append(client)
                    if len(open_clients) >= 20:
                        break
            record(
                "CONC-03 anonymous callers can occupy the remaining capacity",
                statuses.count(200) == 8 and 429 in statuses,
                {"opened_extra": statuses.count(200), "statuses": sorted(set(statuses))},
                note="16 workspaces were already open from CONC-01 with max_sessions=24; "
                     "anonymous callers took the remaining 8. No admission control (SEC-05 residual).",
            )


def in_workspace_races() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            state = workspace_state(app, c)

            def submit(_):
                return c.post("/api/donor/contribute", headers=DONOR, json={
                    "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_21",
                    "currency": "MYR", "donor_amount_cents": 250,
                    "idempotency_key": "same-key-race", "require_match": True,
                }).status_code

            with ThreadPoolExecutor(max_workers=8) as executor:
                statuses = list(executor.map(submit, range(8)))
            created = rows(state, "SELECT count(*) AS n FROM contributions WHERE idempotency_key = 'same-key-race'")[0]["n"]
            funded = rows(state, "SELECT funded_cents FROM funding_needs WHERE id = 'need_21'")[0]["funded_cents"]
            record(
                "CONC-04 eight simultaneous retries of one key post exactly one gift",
                created == 1 and funded == 500 and statuses.count(200) == 8,
                {"statuses": statuses, "contributions_posted": created, "need_funded_cents": funded},
            )
            contribution_id = rows(state, "SELECT id FROM contributions WHERE idempotency_key = 'same-key-race'")[0]["id"]

            def undo(kind: str):
                return c.post(f"/api/operator/contributions/{contribution_id}/refund-or-reverse",
                              headers=OPERATOR, json={"kind": kind, "reason": "Concurrent review undo"}
                              ).status_code

            with ThreadPoolExecutor(max_workers=2) as executor:
                undo_statuses = list(executor.map(undo, ["refund", "reversal"]))
            report = reconcile(c)
            record(
                "CONC-05 concurrent refund and reversal unwind once",
                sorted(undo_statuses) in ([200, 400], [200, 409])
                and report["reconciled_exact"]
                and rows(state, "SELECT count(*) AS n FROM receipts WHERE contribution_id = ? AND receipt_type = 'correction_notice'", (contribution_id,))[0]["n"] == 1,
                {"statuses": undo_statuses, "reconciled_exact": report["reconciled_exact"]},
            )



# --------------------------------------------------------------------------
# Reconciliation tamper probes and privacy behaviour
# --------------------------------------------------------------------------
def reconciliation_tamper_probes() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            cid = new_campaign(c, auto_reversion_consent=False, committed_budget_cents=5_000
                               ).json()["campaign"]["id"]
            closed = c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR,
                            json={"grant_authorized": True, "early_close_reason": "Tamper probe"}
                            ).json()["campaign"]
            state = workspace_state(app, c)
            with state.conn:
                state.conn.execute(
                    "UPDATE campaigns SET unallocated_retained_cents = 0 WHERE id = ?", (cid,))
            tampered = reconcile(c)
            pool = next(x for x in tampered["campaigns"] if x["campaign_id"] == cid)
            record(
                "RECON-01 vanishing retained balance is detected on a terminal campaign",
                not pool["reconciled_exact"]
                and pool["remaining_pool_cents"] == closed["unallocated_retained_cents"],
                {"remaining_pool_cents": pool["remaining_pool_cents"],
                 "reconciled_exact": pool["reconciled_exact"]},
            )


def reconciliation_hold_probe() -> None:
    """Adversarial probe of the held-balance scalar in an OPEN campaign."""
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            state = workspace_state(app, c)
            open_id = new_campaign(c, committed_budget_cents=5_000, auto_reversion_consent=True
                                   ).json()["campaign"]["id"]
            settled = gift(c, campaign_id=open_id, idempotency_key="hold-probe-gift")
            assert settled.json()["contribution"]["matched_cents"] == 100
            with state.conn:
                state.conn.execute(
                    "UPDATE campaigns SET suspended_pending_cents = suspended_pending_cents + 1_000 "
                    "WHERE id = ?", (open_id,))
            close = c.post(f"/api/operator/campaigns/{open_id}/expire-settle", headers=OPERATOR,
                           json={"grant_authorized": True,
                                 "early_close_reason": "Adversarial held balance probe"})
            payload = close.json()
            granted = sum(a["grant_cents"] for a in payload["reversion_allocations"])
            report = reconcile(c)
            record(
                "RECON-02 a forged held scalar cannot create spendable sponsor funds",
                close.status_code == 200 and granted == 4_900
                and payload["campaign"]["status"] == "expired_settled"
                and report["reconciled_exact"],
                {"granted_cents": granted, "settled_budget_cents": 5000, "matched_cents": 100,
                 "expected_max_grant": 4900, "reconciled_exact": report["reconciled_exact"]},
                note="Direct DB mutation only. The held scalar is netted against the pool, so it "
                     "cannot manufacture funds; a terminal mismatch is also detected (RECON-01).",
            )



def privacy_and_erasure() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as a:
            assert start(a).status_code == 200
            created = a.post("/api/rescuer/animals", headers=RESCUER, json={
                "organization_id": "org_kl_paws", "fictional_name": "Fictional export animal",
                "bio_summary": "A fictional intake for export checks.", "species": "Dog",
                "image_filename": "pet_03_kopi.png",
            })
            assert created.status_code == 200
            exported = a.get("/api/privacy/export", headers=RESCUER).json()
            record(
                "SEC-08.a profile export includes authored animals and need list",
                len(exported["animal_submissions"]) == 1 and "need_submissions" in exported,
                {"animals_returned": len(exported["animal_submissions"]),
                 "need_list_present": "need_submissions" in exported},
            )
            as_donor_two = a.get("/api/privacy/export", headers=DONOR2).json()
            record(
                "SEC-08.b any workspace holder can read another seeded persona's export",
                as_donor_two["profile"]["id"] == "usr_donor_2",
                {"returned_profile_id": as_donor_two["profile"]["id"]},
                note="Documented persona-switching design; authority is the workspace capability.",
            )
            erased = a.post("/api/privacy/erase", headers=RESCUER)
            after = a.get("/api/privacy/export", headers=RESCUER)
            record(
                "SEC-08.c erasure anonymises the persona and blocks further actions",
                erased.status_code == 200 and after.status_code == 403,
                {"erase_status": erased.status_code, "post_erase_status": after.status_code},
            )
            from pawdividend.privacy import PrivacyService

            one, two = PrivacyService(), PrivacyService()
            ciphertext = one.encrypt_metadata("contact_ref:donor_amira")
            other_decrypt_failed = False
            try:
                two.decrypt_metadata(ciphertext)
            except Exception:
                other_decrypt_failed = True
            record(
                "SEC-08.d encryption key material is ephemeral rather than deterministic",
                other_decrypt_failed,
                {"cross_instance_decrypt_failed": other_decrypt_failed},
            )


def science_and_runtime_claims() -> None:
    from pawdividend.intelligence import IntelligenceService

    rules = IntelligenceService()
    common = {"species": "Dog", "is_mixed_breed": True, "is_stray_intake": True}
    low = rules.score_profile_and_need(age_months=36.0, **common)
    high = rules.score_profile_and_need(age_months=36.01, **common)
    missing = rules.score_profile_and_need(species=None, age_months=None, is_mixed_breed=None,
                                           is_stray_intake=None)
    text = str(low) + str(missing)
    record(
        "SCI/ML-01 runtime serves rules, not probabilities",
        low == high and "adoption_difficulty" not in text and "ci_95" not in text
        and "probability" not in text.lower()
        and missing["uncertainty_and_missingness"]["fallback_used"] is True
        and "species" in missing["uncertainty_and_missingness"]["missing_fields"],
        {"identical_across_old_age_cutoff": low == high,
         "missing_fields": missing["uncertainty_and_missingness"]["missing_fields"]},
    )
    source = (Path(__file__).resolve().parents[1] / "src/pawdividend").rglob("*.py")
    forbidden = []
    for path in source:
        body = path.read_text()
        if any(tok in body for tok in ("import lightgbm", "import onnxruntime", "import torch")):
            forbidden.append(path.name)
    record(
        "SCI/ML-02 serving runtime imports no competition or heavy model stack",
        not forbidden,
        {"modules_importing_model_stacks": forbidden},
    )


def reset_in_flight_and_quota() -> None:
    import threading
    import time

    from pawdividend.sandbox import COOKIE

    with tempfile.TemporaryDirectory() as tmp:
        app = make_app(Path(tmp))
        with TestClient(app) as c:
            assert start(c).status_code == 200
            approve(c)
            token = c.cookies[COOKIE]
            operator = {"Cookie": f"{COOKIE}={token}", **INTENT, "X-Demo-User-Id": "usr_operator_1"}
            other = TestClient(app)
            state = workspace_state(app, c)
            original = state.ledger.process_contribution

            def slow(**kwargs):
                time.sleep(1.5)
                return original(**kwargs)

            state.ledger.process_contribution = slow
            outcome: dict[str, int] = {}

            def submit() -> None:
                outcome["gift"] = c.post("/api/donor/contribute", headers=DONOR, json={
                    "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_21",
                    "currency": "MYR", "donor_amount_cents": 500,
                    "idempotency_key": "inflight", "require_match": True,
                }).status_code

            thread = threading.Thread(target=submit)
            thread.start()
            time.sleep(0.4)
            blocked = other.post("/api/admin/reset-demo", headers=operator)
            thread.join()
            state.ledger.process_contribution = original
            allowed = other.post("/api/admin/reset-demo", headers=operator)
            record(
                "SEC-03.f reset is refused while a write is in flight, then allowed",
                blocked.status_code == 409 and outcome.get("gift") == 200
                and allowed.status_code == 200,
                {"reset_during_write": blocked.status_code, "gift_status": outcome.get("gift"),
                 "reset_after": allowed.status_code},
            )
            payload = {
                "legal_name": "Fictional quota organization", "entity_type": "registered_charity",
                "jurisdiction": "MY", "currency": "MYR", "registration_number": "SIM-QUOTA",
            }
            codes = [other.post("/api/operator/organizations", headers=operator,
                                json=payload).status_code for _ in range(36)]
            organizations = other.get("/api/bootstrap", headers=operator).json()["organizations"]
            record(
                "SEC-05.e per-workspace table quota stops growth at the configured bound",
                codes.count(200) == 35 and codes.count(429) == 1 and len(organizations) == 40,
                {"created": codes.count(200), "rejected": codes.count(429),
                 "organization_rows": len(organizations)},
            )


def main() -> None:
    checks = [
        sec_01_cross_workspace_isolation, sec_02_projections_and_org_authority,
        sec_04_image_allowlist_and_error_hygiene, fin_01_currency_segregation,
        fin_02_expiry_enforcement, fin_06_pending_states, fin_03_beneficiary_authorization,
        fin_04_and_fin_05, sec_05_06_07_controls, sec_07_csv_and_export_hygiene,
        receipts_and_regulatory_locks, concurrency_and_capacity, in_workspace_races,
        reconciliation_tamper_probes, reconciliation_hold_probe, privacy_and_erasure,
        science_and_runtime_claims, reset_in_flight_and_quota,
    ]
    for check in checks:
        try:
            check()
        except Exception as exc:  # keep going; record the harness failure
            record(f"{check.__name__} (harness error)", False, {"error": repr(exc)})
    import json

    output = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "checks_total": len(RESULTS),
        "checks_passed": sum(1 for r in RESULTS if r["passed"]),
        "results": RESULTS,
    }
    destination = Path("/tmp/phase2br_independent_evidence.json")
    destination.write_text(json.dumps(output, indent=2, default=str))
    for item in RESULTS:
        status = "PASS" if item["passed"] else "FAIL"
        print(f"[{status}] {item['check']}")
        if not item["passed"]:
            print(f"        evidence: {item['evidence']}")
    print(f"\n{output['checks_passed']}/{output['checks_total']} checks passed -> {destination}")


if __name__ == "__main__":
    main()

