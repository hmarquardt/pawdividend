"""Cloudflare Python Worker spike entry point for PawDividend.

STATUS: SPIKE - written to test compatibility; never deployed and never executed on
Cloudflare. Read doc/cloudflare-compatibility-spike.md for verified facts, known
blockers and what remains unverified before relying on this file.

Shape:
* ``Default`` - a browser gets a ``pawdividend_session`` cookie; the cookie token
  names one SQLite-backed Durable Object (``WORKSPACE.getByName(token)``), so one
  browser workspace maps to one Durable Object database. Non-API paths are served
  by Workers Static Assets.
* ``WorkspaceDurableObject`` - runs the existing FastAPI workspace application
  (``pawdividend.app._workspace_app``) through the Workers ASGI adapter. All
  storage goes through ``DurableObjectSqlAdapter`` over ``ctx.storage.sql``; on
  first use the object seeds itself from ``seed_data.SEED_SQL`` because Workers
  have no local database file to copy.
"""

from __future__ import annotations

import json
import secrets
from urllib.parse import urlparse

from workers import DurableObject, Response, WorkerEntrypoint, asgi

# Phase 2F: Python Workers have no threads. Starlette dispatches sync endpoints to a
# threadpool (anyio.to_thread); in this single-threaded, per-object-serialised runtime
# the call is executed inline instead. Must run before FastAPI/Starlette are imported
# so that `fastapi.routing` binds the inline version.
try:  # pragma: no cover - Workers-only
    import starlette.concurrency as _starlette_concurrency

    async def _run_inline(func, *args, **kwargs):
        return func(*args, **kwargs)

    _starlette_concurrency.run_in_threadpool = _run_inline
except Exception:  # pragma: no cover - standalone imports without starlette
    pass

from pawdividend.storage import DurableObjectSqlAdapter
from seed_data import SEED_SQL

COOKIE = "pawdividend_session"


class WorkspaceDurableObject(DurableObject):
    def __init__(self, ctx, env):
        self.ctx = ctx
        self.env = env
        self._asgi = None

    def _seed_if_empty(self, adapter: DurableObjectSqlAdapter) -> None:
        row = adapter.execute(
            "SELECT COUNT(*) AS n FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
        if row is None or int(row["n"]) == 0:
            adapter.executescript(SEED_SQL)
            adapter.commit()

    def _build(self):
        # Imports are local so an import failure names the compatibility blocker.
        from pawdividend.app import _workspace_app
        from pawdividend.intelligence import IntelligenceService
        from pawdividend.privacy import PrivacyService

        adapter = DurableObjectSqlAdapter(self.ctx.storage.sql)
        self._seed_if_empty(adapter)
        workspace = _workspace_app(
            None, IntelligenceService(), PrivacyService(), storage=adapter
        )
        entry = asgi.entrypoint(workspace)
        return entry(self.ctx, self.env)

    async def fetch(self, request):
        if self._asgi is None:
            self._asgi = self._build()
        return await self._asgi.fetch(request)


class Default(WorkerEntrypoint):
    """Edge router: sessions, health, static assets and per-workspace Durable Objects."""

    @staticmethod
    def _cookie_token(request) -> str | None:
        headers = request.headers
        raw = ""
        try:
            raw = headers.get("cookie") or headers.get("Cookie") or ""
        except Exception:
            raw = ""
        if not raw:
            try:
                raw = ", ".join(str(v) for k, v in headers.items() if str(k).lower() == "cookie")
            except Exception:
                raw = ""
        for part in str(raw).split(";"):
            name, _, value = part.strip().partition("=")
            if name == COOKIE and value:
                return value
        return None

    @staticmethod
    def _cookie_header(token: str, secure: bool = True) -> str:
        # Secure is set on every HTTPS request (all deployed traffic); omitted only for
        # plain-http local development so browsers and test clients will send it back.
        parts = [f"{COOKIE}={token}", "Path=/", "HttpOnly", "SameSite=Lax", "Max-Age=1800"]
        if secure:
            parts.insert(2, "Secure")
        return "; ".join(parts)

    async def fetch(self, request):
        parsed = urlparse(request.url)
        path = parsed.path
        secure_cookie = parsed.scheme == "https"
        if path == "/api/session":
            token = self._cookie_token(request) or secrets.token_hex(16)
            return Response(
                json.dumps({"simulated_only": True, "expires_in_seconds": 1800}),
                headers={
                    "content-type": "application/json",
                    "cache-control": "no-store",
                    "set-cookie": self._cookie_header(token, secure_cookie),
                },
                status=200,
            )
        if path == "/api/health":
            return Response(
                json.dumps({"status": "ok", "mode": "sandbox_simulated_only",
                            "live_fundraising_enabled": False}),
                headers={"content-type": "application/json", "cache-control": "no-store"},
                status=200,
            )
        if not path.startswith("/api/"):
            return await self.env.ASSETS.fetch(request)
        token = self._cookie_token(request)
        new_session = token is None
        token = token or secrets.token_hex(16)
        response = await self.env.WORKSPACE.getByName(token).fetch(request)
        if not new_session:
            return response
        headers = dict(response.headers)
        headers["set-cookie"] = self._cookie_header(token, secure_cookie)
        return Response(response.body, headers=headers, status=response.status)
