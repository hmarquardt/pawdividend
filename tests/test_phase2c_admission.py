"""Phase 2C admission-control regressions (anonymous capacity exhaustion, sliding TTL)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from pawdividend.app import create_app

INTENT = {"X-Sandbox-Intent": "demo"}


def _clock_app(tmp_path: Path, **kwargs):
    now = [1_000.0]
    app = create_app(tmp_path / "seed.db", session_clock=lambda: now[0], **kwargs)
    return app, now


def test_per_client_session_cap_is_proportionate_and_reports_retry_after(tmp_path):
    app, _ = _clock_app(tmp_path, max_sessions=24, max_sessions_per_client=3)
    with TestClient(app):
        clients = [TestClient(app) for _ in range(4)]
        statuses = [c.post("/api/session", headers=INTENT).status_code for c in clients]
        blocked = clients[3].post("/api/session", headers=INTENT)
    assert statuses == [200, 200, 200, 429]
    assert "maximum number of demo workspaces" in blocked.json()["detail"]
    assert blocked.headers["retry-after"] == "60"


def test_distinct_clients_share_the_global_capacity_fairly(tmp_path):
    app, _ = _clock_app(tmp_path, max_sessions=3, max_sessions_per_client=3,
                        trust_forwarded_for=True)
    with TestClient(app):
        opened = []
        for index in range(4):
            client = TestClient(app)
            response = client.post(
                "/api/session", headers={**INTENT, "X-Forwarded-For": f"203.0.113.{index}"},
            )
            opened.append(response.status_code)
            last = response
    assert opened == [200, 200, 200, 429]
    assert "at capacity" in last.json()["detail"]
    assert last.headers["retry-after"] == "30"


def test_forwarded_headers_are_ignored_unless_trusted(tmp_path):
    app, _ = _clock_app(tmp_path, max_sessions=24, max_sessions_per_client=1)
    with TestClient(app):
        first = TestClient(app).post(
            "/api/session", headers={**INTENT, "X-Forwarded-For": "198.51.100.1"},
        )
        second = TestClient(app).post(
            "/api/session", headers={**INTENT, "X-Forwarded-For": "198.51.100.2"},
        )
    assert first.status_code == 200
    assert second.status_code == 429  # same peer, spoofed header ignored


def test_creations_per_minute_is_per_client(tmp_path):
    app, now = _clock_app(tmp_path, max_sessions=24, max_sessions_per_client=10,
                          creations_per_client_per_minute=2, trust_forwarded_for=True)
    with TestClient(app):
        headers = {**INTENT, "X-Forwarded-For": "198.51.100.7"}
        codes = [TestClient(app).post("/api/session", headers=headers).status_code for _ in range(3)]
        assert codes[:2] == [200, 200] and codes[2] == 429
        now[0] += 61
        assert TestClient(app).post("/api/session", headers=headers).status_code == 200


def test_sliding_ttl_renews_on_activity_and_expires_idle(tmp_path):
    app, now = _clock_app(tmp_path, session_ttl_seconds=30, max_sessions=4,
                          max_sessions_per_client=4)
    with TestClient(app) as client:
        assert client.post("/api/session", headers=INTENT).status_code == 200
        now[0] += 25
        assert client.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"}).status_code == 200
        now[0] += 25  # t=50: would have expired without renewal at t=25
        assert client.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"}).status_code == 200
        now[0] += 31  # t=81: idle beyond the window
        assert client.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"}).status_code == 401
    assert not app.state.workspaces.sessions


def test_expired_workspace_files_are_removed(tmp_path):
    app, now = _clock_app(tmp_path, session_ttl_seconds=30, max_sessions=4,
                          max_sessions_per_client=4)
    with TestClient(app) as client:
        assert client.post("/api/session", headers=INTENT).status_code == 200
        assert len(list(app.state.workspaces.seed_path.parent.glob("*.db"))) == 2
        now[0] += 31
        assert client.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"}).status_code == 401
        assert list(app.state.workspaces.seed_path.parent.glob("*.db")) == [
            app.state.workspaces.seed_path
        ]


def test_workspace_request_rate_limit_keeps_retry_after(tmp_path):
    from pawdividend.sandbox import REQUESTS_PER_MINUTE

    app, _ = _clock_app(tmp_path, max_sessions=4, max_sessions_per_client=4)
    with TestClient(app) as client:
        assert client.post("/api/session", headers=INTENT).status_code == 200
        for _ in range(REQUESTS_PER_MINUTE):
            client.get("/api/missing", headers={"X-Demo-User-Id": "usr_donor_1"})
        limited = client.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"})
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "10"
