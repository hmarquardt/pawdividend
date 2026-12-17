"""Bounded, disposable browser workspaces for the synthetic loopback sandbox."""

from __future__ import annotations

import asyncio
import secrets
import shutil
import threading
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic
from typing import Callable

from fastapi import FastAPI
from starlette.requests import ClientDisconnect, Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

COOKIE = "pawdividend_session"
MAX_BODY_BYTES = 32 * 1024
MAX_IN_FLIGHT = 8
REQUESTS_PER_MINUTE = 180


@dataclass
class Workspace:
    app: FastAPI
    expires_at: float
    requests: deque[float] = field(default_factory=deque)
    active: int = 0
    last_reset: float | None = None
    client_key: str = "unknown"


class SandboxWorkspaces:
    """Dispatch every private API request to exactly one independent SQLite database."""

    def __init__(
        self, app: ASGIApp, *, seed_path: Path, build_app: Callable[[Path], FastAPI],
        clock: Callable[[], float] = monotonic, ttl_seconds: int = 1800,
        max_sessions: int = 24, max_sessions_per_client: int = 3,
        creations_per_client_per_minute: int = 6, secure_cookie: bool = False,
        trust_forwarded_for: bool = False,
    ) -> None:
        self.app = app
        self.seed_path = seed_path
        self.build_app = build_app
        self.clock = clock
        self.ttl_seconds = ttl_seconds
        self.max_sessions = max_sessions
        self.max_sessions_per_client = max_sessions_per_client
        self.creations_per_client_per_minute = creations_per_client_per_minute
        self.secure_cookie = secure_cookie
        self.trust_forwarded_for = trust_forwarded_for
        self.sessions: dict[str, Workspace] = {}
        self.client_sessions: dict[str, set[str]] = {}
        self.client_creations: dict[str, deque[float]] = {}
        self.lock = threading.Lock()

    def _build(self) -> FastAPI:
        db = self.seed_path.parent / f"{secrets.token_hex(16)}.db"
        shutil.copyfile(self.seed_path, db)
        try:
            return self.build_app(db)
        except Exception:
            db.unlink(missing_ok=True)
            raise

    @staticmethod
    def _dispose(app: FastAPI) -> None:
        app.state.conn.close()
        for suffix in ("", "-wal", "-shm"):
            Path(str(app.state.db_path) + suffix).unlink(missing_ok=True)

    def cleanup(self) -> None:
        with self.lock:
            now = self.clock()
            expired = [token for token, ws in self.sessions.items() if ws.expires_at <= now and not ws.active]
            for token in expired:
                self._forget_locked(token)
            for key, creations in list(self.client_creations.items()):
                while creations and creations[0] <= now - 60:
                    creations.popleft()
                if not creations:
                    self.client_creations.pop(key, None)

    def close(self) -> None:
        with self.lock:
            for ws in self.sessions.values():
                self._dispose(ws.app)
            self.sessions.clear()
            self.client_sessions.clear()
            self.client_creations.clear()

    def _forget_locked(self, token: str) -> None:
        """Drop a workspace and its client bookkeeping. Caller holds ``self.lock``."""
        ws = self.sessions.pop(token, None)
        if ws is None:
            return
        holders = self.client_sessions.get(ws.client_key)
        if holders is not None:
            holders.discard(token)
            if not holders:
                self.client_sessions.pop(ws.client_key, None)
        self._dispose(ws.app)

    def client_identity(self, request: Request) -> str:
        """Return a coarse client key used only for admission accounting."""
        if self.trust_forwarded_for:
            forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            if forwarded:
                return f"xff:{forwarded}"
        client = request.client
        return f"peer:{client.host}" if client and client.host else "peer:unknown"

    @staticmethod
    def _deny(status: int, message: str, retry_after: int | None = None) -> JSONResponse:
        headers = {"Retry-After": str(int(retry_after))} if retry_after else None
        return JSONResponse({"detail": message}, status_code=status, headers=headers)

    def _session_response(self, ws: Workspace, now: float) -> JSONResponse:
        return JSONResponse(
            {"simulated_only": True, "expires_in_seconds": int(max(0, ws.expires_at - now))}
        )

    def _resolve(self, request: Request) -> Workspace | JSONResponse:
        token = request.cookies.get(COOKIE, "")
        now = self.clock()
        client_key = self.client_identity(request)
        with self.lock:
            ws = self.sessions.get(token)
            if ws and now >= ws.expires_at:
                self._forget_locked(token)
                ws = None
            if request.url.path == "/api/session":
                if request.method != "POST":
                    return self._deny(405, "Use POST to open a sandbox.")
                if ws is not None:
                    ws.expires_at = now + self.ttl_seconds
                    return self._session_response(ws, now)
                held = self.client_sessions.setdefault(client_key, set())
                for stale_token in [t for t in held if t not in self.sessions]:
                    held.discard(stale_token)
                creations = self.client_creations.setdefault(client_key, deque())
                while creations and creations[0] <= now - 60:
                    creations.popleft()
                if len(self.sessions) >= self.max_sessions:
                    return self._deny(
                        429, "The sandbox is at capacity. Try again in a moment.", retry_after=30,
                    )
                if len(held) >= self.max_sessions_per_client:
                    return self._deny(
                        429,
                        "This browser already holds the maximum number of demo workspaces. "
                        "Reset one or use a separate browser profile.",
                        retry_after=60,
                    )
                if len(creations) >= self.creations_per_client_per_minute:
                    return self._deny(
                        429,
                        "Too many demo workspaces were opened from this client. Try again shortly.",
                        retry_after=60,
                    )
                token = secrets.token_urlsafe(32)
                ws = Workspace(self._build(), now + self.ttl_seconds, client_key=client_key)
                self.sessions[token] = ws
                held.add(token)
                creations.append(now)
                response = self._session_response(ws, now)
                response.set_cookie(COOKIE, token, httponly=True, secure=self.secure_cookie,
                                    samesite="strict", path="/api", max_age=self.ttl_seconds)
                return response
            if ws is None:
                return self._deny(401, "Open a sandbox session before accessing demo data.")
            ws.expires_at = now + self.ttl_seconds
            while ws.requests and ws.requests[0] <= now - 60:
                ws.requests.popleft()
            if len(ws.requests) >= REQUESTS_PER_MINUTE or ws.active >= MAX_IN_FLIGHT:
                return self._deny(429, "The workspace request limit was reached. Try again later.",
                                  retry_after=10)
            ws.requests.append(now)
            if request.url.path == "/api/admin/reset-demo":
                if request.method != "POST":
                    return self._deny(405, "Use POST to reset the workspace.")
                if not ws.app.state.is_operator(request.headers.get("x-demo-user-id")):
                    return self._deny(403, "Select the fictional charity operator to reset this workspace.")
                if ws.active:
                    return self._deny(409, "Wait for requests in this workspace to finish before resetting.")
                if ws.last_reset is not None and now - ws.last_reset < 15:
                    return self._deny(429, "Wait before resetting this workspace again.", retry_after=15)
                replacement = self._build()
                retired = ws.app
                ws.app = replacement
                ws.last_reset = now
                self._dispose(retired)
                return JSONResponse({"status": "reset_complete", "simulated_only": True})
            ws.active += 1
            return ws

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api/") or scope["path"] == "/api/health":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        ws = None

        async def secured_send(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", []).extend([
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"x-robots-tag", b"noindex, nofollow"),
                ])
            await send(message)

        try:
            if request.method not in {"GET", "HEAD", "POST"}:
                await self._deny(405, "Unsupported request method.")(scope, receive, secured_send)
                return
            if request.method == "POST":
                origin = request.headers.get("origin")
                own_origin = f"{request.url.scheme}://{request.url.netloc}"
                if (request.headers.get("x-sandbox-intent") != "demo"
                        or request.headers.get("sec-fetch-site") == "cross-site"
                        or (origin is not None and origin != own_origin)):
                    await self._deny(403, "Sandbox writes require same-origin demo intent.")(scope, receive, secured_send)
                    return
            raw_length = request.headers.get("content-length")
            if raw_length is not None and (not raw_length.isascii() or not raw_length.isdigit() or len(raw_length) > 9):
                await self._deny(400, "Invalid request length.")(scope, receive, secured_send)
                return
            if raw_length is not None and int(raw_length) > MAX_BODY_BYTES:
                await self._deny(413, "Sandbox request is too large.")(scope, receive, secured_send)
                return
            # Reserve capacity before receiving a body. Session creation and reset accept no payload.
            is_control = scope["path"] in {"/api/session", "/api/admin/reset-demo"}
            if is_control:
                async with asyncio.timeout(5):
                    event = await receive()
                if event["type"] == "http.disconnect":
                    return
                if event.get("body") or event.get("more_body"):
                    await self._deny(400, "This workspace control takes no request body.")(scope, receive, secured_send)
                    return
            self.cleanup()
            result = self._resolve(request)
            if isinstance(result, JSONResponse):
                await result(scope, receive, secured_send)
                return
            ws = result
            chunks = bytearray()
            async with asyncio.timeout(5):
                async for chunk in request.stream():
                    if len(chunks) + len(chunk) > MAX_BODY_BYTES:
                        await self._deny(413, "Sandbox request is too large.")(scope, receive, secured_send)
                        return
                    chunks.extend(chunk)

            async def replay():
                if replay.pending:
                    replay.pending = False
                    return {"type": "http.request", "body": bytes(chunks), "more_body": False}
                return await receive()

            replay.pending = True
            await ws.app(scope, replay, secured_send)
        except TimeoutError:
            await self._deny(408, "Sandbox request timed out.")(scope, receive, secured_send)
        except ClientDisconnect:
            return
        finally:
            if ws:
                with self.lock:
                    ws.active -= 1
