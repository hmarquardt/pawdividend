"""Regression cases for the audit's financial and workspace findings."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pawdividend.app import create_app

INTENT = {"X-Sandbox-Intent": "demo"}
DONOR = {"X-Demo-User-Id": "usr_donor_1", **INTENT}
SPONSOR = {"X-Demo-User-Id": "usr_sponsor_1", **INTENT}
OPERATOR = {"X-Demo-User-Id": "usr_operator_1", **INTENT}
RESCUER = {"X-Demo-User-Id": "usr_rescuer_1", **INTENT}


def start(client):
    return client.post("/api/session", headers=INTENT)


@pytest.fixture
def app(tmp_path: Path):
    return create_app(db_path=tmp_path / "seed.db")


def campaign(client, **overrides):
    response = client.post(
        "/api/sponsor/campaigns", headers=SPONSOR, json={
            "title": "Audit fixture campaign", "sponsor_org_name": "Fictional sponsor",
            "committed_budget_cents": 2000, "currency": "MYR",
            "jurisdiction_scope": "MY", "auto_reversion_consent": True, **overrides,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["campaign"]["id"]


def gift(client, campaign_id="cmp_malaysia_overlooked", **overrides):
    return client.post("/api/donor/contribute", headers=DONOR, json={
        "campaign_id": campaign_id, "need_id": "need_21", "donor_amount_cents": 100,
        "idempotency_key": "audit-gift-1", "currency": "MYR", "require_match": True,
        **overrides,
    })


def approve(client):
    assert client.post("/api/operator/needs/need_21/review", headers=OPERATOR, json={
        "decision": "approved", "note": "Fictional evidence",
    }).status_code == 200


def test_sec01_independent_state(app):
    with TestClient(app) as a, TestClient(app) as b:
        start(a)
        start(b)
        cid = campaign(a)
        assert cid not in b.get("/api/bootstrap", headers=SPONSOR).text


def test_sec02_rescuer_foreign_org_and_donor_projection(app):
    with TestClient(app) as c:
        start(c)
        response = c.post("/api/rescuer/animals", headers=RESCUER, json={
            "organization_id": "org_us_austin_demo", "fictional_name": "Fictional cat",
            "bio_summary": "A fictional intake.", "species": "Cat",
        })
        assert response.status_code == 403
        data = c.get("/api/bootstrap", headers=DONOR).json()
        assert all(x["donor_user_id"] == "usr_donor_1" for x in data["recent_contributions"])
        assert all("registration_number" not in x for x in data["organizations"])


def test_sec03_reset_does_not_erase_other_session(app):
    with TestClient(app) as a, TestClient(app) as b:
        start(a)
        start(b)
        cid = campaign(a)
        assert b.post("/api/admin/reset-demo", headers=DONOR).status_code == 403
        assert b.post("/api/admin/reset-demo", headers=OPERATOR).status_code == 200
        assert cid in a.get("/api/bootstrap", headers=SPONSOR).text


def test_fin01_currency_rejected_before_posting(app):
    with TestClient(app) as c:
        start(c)
        approve(c)
        cid = campaign(c, currency="USD", jurisdiction_scope="BOTH")
        assert gift(c, cid, currency="USD").status_code == 409


def test_fin02_early_close_requires_explicit_reason(app):
    with TestClient(app) as c:
        start(c)
        response = c.post("/api/operator/campaigns/cmp_malaysia_overlooked/expire-settle",
                          headers=OPERATOR, json={"grant_authorized": True})
        assert response.status_code == 409


def test_fin03_partner_suspension_prevents_match(app):
    with TestClient(app) as c:
        start(c)
        assert c.post("/api/operator/organizations/org_kl_paws/verify", headers=OPERATOR, json={
            "status": "suspended", "evidence_note": "Audit suspension",
        }).status_code == 200
        assert gift(c, need_id="need_03").status_code == 409


def test_fin04_refund_after_close_has_sponsor_disposition(app):
    with TestClient(app) as c:
        start(c)
        approve(c)
        cid = campaign(c)
        settled = gift(c, cid)
        assert settled.status_code == 200
        contribution_id = settled.json()["contribution"]["id"]
        assert c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR, json={
            "grant_authorized": True, "early_close_reason": "Audit exercise",
        }).status_code == 200
        response = c.post(f"/api/operator/contributions/{contribution_id}/refund-or-reverse",
                          headers=OPERATOR, json={"kind": "refund"})
        assert response.status_code == 200
        assert response.json()["sponsor_adjustment"]["receipt_type"] == "sponsor_adjustment"
        reconciliation = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        pool = next(x for x in reconciliation["campaigns"] if x["campaign_id"] == cid)
        assert pool["remaining_pool_cents"] == 0 and pool["reconciled_exact"]


def test_fin05_retry_payload_conflict(app):
    with TestClient(app) as c:
        start(c)
        approve(c)
        assert gift(c).status_code == 200
        assert gift(c, donor_amount_cents=101).status_code == 409


def test_sec05_request_body_limit(app):
    with TestClient(app) as c:
        start(c)
        r = c.post("/api/sponsor/preview", headers=SPONSOR, json={
            "committed_budget_cents": 100, "currency": "MYR", "padding": "x" * 35000,
        })
        assert r.status_code == 413


def database(app, client):
    from pawdividend.sandbox import COOKIE

    return app.state.workspaces.sessions[client.cookies[COOKIE]].app.state


def test_no_session_no_access_cross_session_identifier_expiration_and_capacity(tmp_path):
    now = [10.0]
    app = create_app(tmp_path / "seed.db", session_clock=lambda: now[0],
                     session_ttl_seconds=30, max_sessions=2)
    with TestClient(app) as a:
        b = TestClient(app)
        third = TestClient(app)
        assert a.get("/api/bootstrap", headers=OPERATOR).status_code == 401
        assert a.post("/api/session", headers={**INTENT, "Origin": "https://different.example"}).status_code == 403
        assert start(a).status_code == start(b).status_code == 200
        assert start(third).status_code == 429
        approve(a)
        c = gift(a).json()["contribution"]
        response = b.post(f"/api/operator/contributions/{c['id']}/refund-or-reverse",
                          headers=OPERATOR, json={"kind": "refund"})
        assert response.status_code == 400
        assert c["id"] not in b.get("/api/operator/export/json", headers=OPERATOR).text
        assert c["id"] not in b.get("/api/operator/export/csv", headers=OPERATOR).text
        assert a.post("/api/admin/reset-demo", headers={"X-Demo-User-Id": "usr_operator_1"}).status_code == 403
        now[0] = 40
        assert a.get("/api/bootstrap", headers=DONOR).status_code == 401
        assert not app.state.workspaces.sessions
        assert list(app.state.workspaces.seed_path.parent.glob("*.db")) == [app.state.workspaces.seed_path]
        now[0] = 71
        assert start(third).status_code == 200
        assert c["id"] not in third.get("/api/operator/export/json", headers=OPERATOR).text


def test_expiration_boundary_and_pending_authorization_are_resumable(app):
    from datetime import datetime, timedelta

    with TestClient(app) as c:
        start(c)
        approve(c)
        cid = campaign(c)
        state = database(app, c)
        ends = datetime.fromisoformat(state.conn.execute(
            "SELECT expires_at FROM campaigns WHERE id = ?", (cid,),
        ).fetchone()[0])
        state.ledger._clock = lambda: ends - timedelta(microseconds=1)
        assert gift(c, cid).status_code == 200
        state.ledger._clock = lambda: ends
        assert gift(c, cid, idempotency_key="boundary-gift").status_code == 409
        path = f"/api/operator/campaigns/{cid}/expire-settle"
        pending = c.post(path, headers=OPERATOR, json={"grant_authorized": False}).json()
        assert pending["campaign"]["status"] == "expired_pending_authorization"
        assert pending["sponsor_statement"] is None
        settled = c.post(path, headers=OPERATOR, json={"grant_authorized": True}).json()
        assert settled["campaign"]["status"] == "expired_settled"
        assert settled["sponsor_statement"]
        assert c.post(path, headers=OPERATOR, json={}).json()["already_settled"] is True


def test_suspended_campaign_rechecks_current_route_on_resume(app):
    with TestClient(app) as c:
        start(c)
        cid = campaign(c)
        posted = gift(c, cid, need_id="need_03")
        assert posted.status_code == 200
        assert posted.json()["contribution"]["resolved_administering_charity_id"] == "org_kl_paws"
        verify = "/api/operator/organizations/org_kl_paws/verify"
        assert c.post(verify, headers=OPERATOR, json={
            "status": "suspended", "evidence_note": "Fictional partner suspension",
        }).status_code == 200
        close = f"/api/operator/campaigns/{cid}/expire-settle"
        held = c.post(close, headers=OPERATOR, json={"early_close_reason": "Fictional early close"}).json()
        assert held["campaign"]["status"] == "expired_suspended_pending"
        assert held["campaign"]["suspended_pending_cents"] == 1900
        assert held["reversion_allocations"] == []
        assert c.post(close, headers=OPERATOR, json={}).json()["reversion_allocations"] == []
        assert c.post(verify, headers=OPERATOR, json={
            "status": "verified", "evidence_note": "Fictional partner reinstatement",
        }).status_code == 200
        final = c.post(close, headers=OPERATOR, json={"grant_authorized": True}).json()
        assert final["campaign"]["status"] == "expired_settled"
        assert final["campaign"]["suspended_pending_cents"] == 0


def test_reconciliation_detects_equal_opposite_need_errors_and_currency_corruption(app):
    with TestClient(app) as c:
        start(c)
        db = database(app, c).conn
        assert c.get("/api/operator/reconcile", headers=OPERATOR).json()["reconciled_exact"]
        with db:
            db.execute("UPDATE funding_needs SET funded_cents = funded_cents + 1 WHERE id = 'need_01'")
            db.execute("UPDATE funding_needs SET funded_cents = funded_cents - 1 WHERE id = 'need_09'")
        report = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        assert not report["reconciled_exact"]
        assert not report["invariant_charitable_net_matches_needs"]
        assert sum(i["code"] == "need_balance" for i in report["issues"]) == 2
        with db:
            db.execute("UPDATE ledger_entries SET currency = 'USD' WHERE need_id = 'need_01'")
        report = c.get("/api/operator/reconcile", headers=OPERATOR).json()
        assert set(report["by_currency"]) == {"MYR", "USD"}
        assert any(i["code"] == "posting_campaign_currency" for i in report["issues"])
        assert "charitable_restricted_net_cents" not in report


def test_unrecognized_portrait_is_a_client_validation_error(app):
    with TestClient(app) as c:
        start(c)
        response = c.post("/api/rescuer/animals", headers=RESCUER, json={
            "organization_id": "org_kl_paws", "fictional_name": "Fictional cat",
            "bio_summary": "A fictional intake.", "species": "Cat", "image_filename": "unknown.png",
        })
        assert response.status_code == 400
        assert response.json()["detail"] == "Select a bundled synthetic portrait."


def test_randomized_minor_units_and_concurrent_refund_race(app):
    from concurrent.futures import ThreadPoolExecutor
    from random import Random

    with TestClient(app) as c:
        start(c)
        approve(c)
        rng = Random(42)
        amounts = [rng.randrange(1, 200) for _ in range(25)]
        successes = []
        for i, amount in enumerate(amounts):
            response = gift(c, donor_amount_cents=amount, idempotency_key=f"random-gift-{i}")
            assert response.status_code == 200
            record = response.json()
            assert record["receipt"]["donor_gift_cents"] == amount
            assert record["contribution"]["matched_cents"] == amount
            successes.append(record["contribution"]["id"])
        def undo(kind):
            return c.post(f"/api/operator/contributions/{successes[0]}/refund-or-reverse",
                          headers=OPERATOR, json={"kind": kind}).status_code
        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(undo, ["refund", "reversal"]))
        assert sorted(statuses) == [200, 400]
        assert c.get("/api/operator/reconcile", headers=OPERATOR).json()["reconciled_exact"]


def test_known_duplicate_is_replayed_even_after_suspension(app):
    with TestClient(app) as c:
        start(c)
        approve(c)
        settled = gift(c).json()
        assert c.post("/api/operator/organizations/org_kl_paws/verify", headers=OPERATOR, json={
            "status": "suspended", "evidence_note": "Fictional suspension following valid settlement",
        }).status_code == 200
        replay = gift(c).json()
        assert replay["idempotent_replay"] and replay["receipt"]["id"] == settled["receipt"]["id"]
        assert gift(c, idempotency_key="fresh-suspended-transaction").status_code == 409


def test_scoring_does_not_infer_probabilities_from_age_thresholds():
    from pawdividend.intelligence import IntelligenceService

    rules = IntelligenceService()
    common = {"species": "Dog", "is_mixed_breed": True, "is_stray_intake": True}
    before = rules.score_profile_and_need(age_months=36.0, **common)
    after = rules.score_profile_and_need(age_months=36.01, **common)
    assert before == after
    assert "adoption_difficulty" not in before
    assert "ci_95" not in str(before)


def test_currency_scope_strict_inputs_and_no_room_for_match(app):
    with TestClient(app) as c:
        start(c)
        approve(c)
        response = c.post("/api/sponsor/campaigns", headers=SPONSOR, json={
            "title": "Invalid scope", "sponsor_org_name": "Fictional sponsor",
            "currency": "USD", "jurisdiction_scope": "MY", "committed_budget_cents": 2000,
        })
        assert response.status_code == 409
        assert gift(c, donor_amount_cents=True).status_code == 422
        need = database(app, c).conn.execute(
            "SELECT target_cents FROM funding_needs WHERE id = 'need_21'",
        ).fetchone()
        assert gift(c, donor_amount_cents=need[0]).status_code == 409
        assert gift(c, donor_amount_cents=need[0], require_match=False).json()["contribution"]["matched_cents"] == 0


def test_workspace_rate_limit_does_not_spill_into_another_session(app):
    from pawdividend.sandbox import REQUESTS_PER_MINUTE

    with TestClient(app) as a:
        b = TestClient(app)
        assert start(a).status_code == start(b).status_code == 200
        for _ in range(REQUESTS_PER_MINUTE):
            assert a.get("/api/missing", headers=DONOR).status_code == 404
        assert a.get("/api/bootstrap", headers=DONOR).status_code == 429
        assert b.get("/api/bootstrap", headers=DONOR).status_code == 200


def test_resource_quota_rolls_back_extra_workspace_records(app):
    with TestClient(app) as c:
        start(c)
        path = "/api/operator/organizations"
        payload = {
            "legal_name": "Fictional intake organization", "entity_type": "registered_charity",
            "jurisdiction": "MY", "currency": "MYR", "registration_number": "SIM-QUOTA",
        }
        for _ in range(35):
            assert c.post(path, headers=OPERATOR, json=payload).status_code == 200
        assert c.post(path, headers=OPERATOR, json=payload).status_code == 429
        assert len(c.get("/api/bootstrap", headers=OPERATOR).json()["organizations"]) == 40


def test_welfare_simulation_and_real_sandbox_ledger_post_same_awards(app):
    from pawdividend.allocation_research import allocate_reversion_grants
    from pawdividend.eligibility import NEED_ROUTES

    with TestClient(app) as c:
        start(c)
        approve(c)
        cid = campaign(c, committed_budget_cents=17_777)
        db = database(app, c).conn
        candidates = [
            {**dict(row), "remaining_cents": row["target_cents"] - row["funded_cents"]}
            for row in db.execute(NEED_ROUTES + " WHERE fn.eligibility_status = 'approved' AND fn.currency = 'MYR'")
            if row["route_id"] and row["completion_status"] != "verified_completed"
        ]
        expected = allocate_reversion_grants(candidates, budget_cents=17_777)
        response = c.post(f"/api/operator/campaigns/{cid}/expire-settle", headers=OPERATOR, json={
            "early_close_reason": "Synthetic allocation parity exercise", "grant_authorized": True,
        })
        assert response.status_code == 200
        actual = response.json()["reversion_allocations"]
        assert [(r["need_id"], r["grant_cents"]) for r in actual] == [
            (r["id"], r["grant_cents"]) for r in expected
        ]
        posted = db.execute(
            """SELECT need_id, amount_cents FROM ledger_entries WHERE campaign_id = ?
               AND entry_type = 'reversion_grant' AND bucket = 'charitable_restricted' ORDER BY id""",
            (cid,),
        )
        assert [tuple(row) for row in posted] == [(r["id"], r["grant_cents"]) for r in expected]
        assert sum(r["grant_cents"] for r in actual) == 17_777
        assert c.get("/api/operator/reconcile", headers=OPERATOR).json()["reconciled_exact"]
