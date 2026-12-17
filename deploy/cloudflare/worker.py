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

import secrets

from workers import DurableObject, Response, WorkerEntrypoint, asgi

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
        return asgi.entrypoint(workspace)

    async def fetch(self, request):
        if self._asgi is None:
            self._asgi = self._build()
        return await self._asgi.fetch(request)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        from urllib.parse import urlparse

        path = urlparse(request.url).path
        if not path.startswith("/api/"):
            return await self.env.ASSETS.fetch(request)
        token = None
        for part in (request.headers.get("cookie") or "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == COOKIE and value:
                token = value
                break
        new_session = token is None
        token = token or secrets.token_hex(16)
        response = await self.env.WORKSPACE.getByName(token).fetch(request)
        if not new_session:
            return response
        headers = dict(response.headers)
        headers["set-cookie"] = (
            f"{COOKIE}={token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=1800"
        )
        return Response(response.body, headers=headers, status=response.status)
