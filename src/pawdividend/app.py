"""Workstreams 4-8 & Amendment: FastAPI sandbox application with strict interface separation."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sqlite3
import threading
import uuid
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from aifurgood.config import ARTIFACTS_PUBLIC_DIR, GLOBAL_SEED
from aifurgood.governance import load_json, utc_now_iso
from pawdividend.advisory import AdoptionOutcomeComparator, advisory_public_metadata
from pawdividend.care_runway import CareRunwayPlanner
from pawdividend.allocation_research import (
    compare_all_policies,
    generate_independent_synthetic_cohort,
)
from pawdividend.charity_admin import CharityAdminService, OrganizationComplianceError
from pawdividend.config import (
    ANALYTICS_SITE_ID_ENV,
    BUNDLED_DEMO_PORTRAITS,
    CANONICAL_ORIGIN,
    CONTENT_SECURITY_POLICY,
    DEFAULT_SESSION_TTL_SECONDS,
    DEMO_IMAGES_DIR,
    LIVE_FUNDRAISING_ENABLED,
    PARENT_BRAND,
    PROTOTYPE_WATERMARK,
    STATIC_DIR,
    LiveFundraisingDisabledError,
    assert_sandbox_only,
    analytics_site_id_from_env,
)
from pawdividend.db import connect_db
from pawdividend.demo_data import reset_demo_database
from pawdividend.eligibility import NEED_ROUTES
from pawdividend.intelligence import IntelligenceService
from pawdividend.ledger import (
    AccountingLedger,
    DonorRestrictionError,
    MatchUnavailableError,
    LifecycleConflictError,
)
from pawdividend.payment_adapter import SimulatedPaymentAdapter
from pawdividend.privacy import AuthorizationError, PrivacyService, PrivacyViolationError
from pawdividend.storage import (
    DurableObjectSqlAdapter,
    DurableObjectSqlEmulator,
    SqliteTransactionAdapter,
    make_lock,
    resolve_storage_backend,
)
from pawdividend.receipts import ReceiptService
from pawdividend.sandbox import SandboxWorkspaces
from pawdividend.sustainability import sustainability_model

logger = logging.getLogger(__name__)

ANALYTICS_PLACEHOLDER = "<!-- CFLAB_ANALYTICS -->"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "testserver"}
PREVIEW_SUFFIXES = (".workers.dev", ".pages.dev")

FAVICON_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
    "<rect width='64' height='64' rx='14' fill='#0e4d45'/>"
    "<circle cx='16' cy='20' r='6' fill='#f6f4ee'/>"
    "<circle cx='32' cy='13' r='6' fill='#f6f4ee'/>"
    "<circle cx='48' cy='20' r='6' fill='#f6f4ee'/>"
    "<ellipse cx='32' cy='43' rx='15' ry='14' fill='#f6f4ee'/></svg>"
)
INLINE_SVG_FAVICON = "data:image/svg+xml," + quote(FAVICON_SVG, safe="")


def analytics_script_tag(request: Request) -> str:
    """Return the first-party CFLab tag only on an approved public host with a site id."""
    site_id = analytics_site_id_from_env()
    if not site_id:
        return ""
    host = (request.url.hostname or "").lower()
    if not host or host in LOCAL_HOSTS or host.endswith(PREVIEW_SUFFIXES):
        return ""
    return (
        f'<script defer src="/static/analytics.js" data-site="{site_id}" '
        'data-collector="https://analytics.aismallbizguru.com/collect"></script>'
    )


def render_index_html(request: Request) -> str:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return html.replace(ANALYTICS_PLACEHOLDER, analytics_script_tag(request))


def render_404_html(request: Request) -> str:
    """Branded 404: noindex, inline favicon, zero analytics, recovery links."""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <meta name="color-scheme" content="light">
  <meta name="theme-color" content="#0e4d45">
  <title>Page not found — PawDividend</title>
  <link rel="icon" type="image/svg+xml" href="{INLINE_SVG_FAVICON}">
  <link rel="stylesheet" href="/static/styles.css">
</head>
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <header class="top-header">
    <div class="header-inner">
      <div class="brand-block">
        <span class="brand-mark" aria-hidden="true">PD</span>
        <div>
          <h1>PawDividend</h1>
          <p class="subtitle">Page not found</p>
        </div>
      </div>
    </div>
  </header>
  <main id="main" class="container">
    <section class="card">
      <h2>That address is not part of the local sandbox</h2>
      <p class="muted">PawDividend is a simulated fundraising workspace. Nothing was charged, saved, or published.</p>
      <p><a class="btn btn-primary" href="/">Return to PawDividend</a></p>
    </section>
  </main>
  <footer class="site-footer">
    <p class="small muted">PawDividend is a project of Elastic Banana. Simulation only — no real payments or official tax receipts.</p>
  </footer>
</body>
</html>
"""

def bundled_portrait_allowlist(demo_dir: Path | None = None) -> dict[str, Path]:
    """Allowed synthetic portraits for every runtime (Phase 6B defect fix).

    Cloudflare Python Workers serve static assets through the ASSETS binding, so a
    filesystem glob of DEMO_IMAGES_DIR is empty there and every non-null portrait was
    rejected with HTTP 400. The static bundled allowlist keeps validation identical
    everywhere; a missing local file degrades inside ``estimate_photo_quality``.
    """
    base = Path(demo_dir) if demo_dir is not None else DEMO_IMAGES_DIR
    names = set(BUNDLED_DEMO_PORTRAITS)
    try:
        for path in base.glob("pet_*.png"):
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= 1_000_000:
                names.add(path.name)
    except OSError:
        pass
    return {name: base / name for name in sorted(names)}


ALLOWED_IMAGES = bundled_portrait_allowlist()


class SandboxRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CampaignCreateRequest(SandboxRequest):
    sponsor_org_name: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=3, max_length=160)
    currency: str = Field(pattern="^(MYR|USD)$")
    jurisdiction_scope: str = Field("MY", pattern="^(MY|US|BOTH)$")
    eligible_states: list[str] = Field(default_factory=lambda: ["ALL"], min_length=1, max_length=20)
    eligible_categories: list[str] = Field(default_factory=lambda: ["ALL"], min_length=1, max_length=20)
    max_match_per_contrib_cents: int = Field(10_000, gt=0, strict=True, le=500_000)
    committed_budget_cents: int = Field(..., gt=0, strict=True, le=50_000_000)
    admin_allowance_cents: int = Field(0, ge=0, strict=True, le=5_000_000)
    auto_reversion_consent: bool = False
    settle_immediately: bool = True
    duration_days: int = Field(30, ge=1, le=365)


class ContributionRequest(SandboxRequest):
    campaign_id: str
    need_id: str
    currency: str = Field(pattern="^(MYR|USD)$")
    donor_amount_cents: int = Field(..., gt=0, strict=True, le=10_000_000)
    idempotency_key: str = Field(..., min_length=3, max_length=120)
    payment_outcome: str = Field("settled", pattern="^(settled|failed|canceled)$")
    require_match: bool = False


class AnimalCreateRequest(SandboxRequest):
    organization_id: str
    fictional_name: str = Field(..., min_length=2, max_length=80)
    species: str | None = Field(None, pattern="^(Dog|Cat)$")
    age_months: float | None = Field(None, ge=0.0, le=300.0)
    is_mixed_breed: bool | None = None
    is_stray_intake: bool | None = None
    sterilized_or_vaccinated: bool = True
    state_region: str = Field("Selangor", min_length=2, max_length=60)
    bio_summary: str = Field(..., min_length=5, max_length=400)
    image_filename: str | None = None


class NeedCreateRequest(SandboxRequest):
    animal_id: str | None = None
    organization_id: str
    need_scope: str = Field("animal_specific", pattern="^(animal_specific|shared_shelter)$")
    category: str = Field("medical_treatment", min_length=2, max_length=60)
    title: str = Field(..., min_length=3, max_length=140)
    currency: str = Field(pattern="^(MYR|USD)$")
    target_cents: int = Field(..., gt=0, strict=True, le=10_000_000)
    urgency_tier: str = Field("medium", pattern="^(critical|high|medium|routine)$")
    has_supporting_doc: bool = True
    supporting_doc_ref: str = Field("SIM-DOC-UPLOAD.pdf", max_length=120)


class OrganizationCreateRequest(SandboxRequest):
    legal_name: str = Field(..., min_length=3, max_length=140)
    entity_type: str = Field(..., pattern="^(registered_charity|independent_rescuer)$")
    jurisdiction: str = Field("MY", pattern="^(MY|US)$")
    currency: str = Field(pattern="^(MYR|USD)$")
    registration_type: str = Field("ROS_SOCIETY", min_length=2, max_length=60)
    registration_number: str = Field(..., min_length=2, max_length=60)
    tax_status: str = Field("Unverified Default Status", max_length=120)
    state_region: str = Field("Selangor", max_length=60)
    supporting_evidence_note: str = Field("", max_length=300)
    administering_charity_id: str | None = None


class OrganizationVerifyRequest(SandboxRequest):
    status: str = Field(..., pattern="^(verified|unverified|suspended)$")
    evidence_note: str = Field(..., min_length=3, max_length=300)
    enable_official_tax_receipts: bool = False


class NeedReviewRequest(SandboxRequest):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    note: str = Field("", max_length=300)


class NeedCompletionRequest(SandboxRequest):
    completion_note: str = Field(..., min_length=3, max_length=300)


class ExpireSettleRequest(SandboxRequest):
    grant_authorized: bool = False
    early_close_reason: str | None = Field(None, min_length=3, max_length=200)


class RefundReversalRequest(SandboxRequest):
    kind: str = Field("refund", pattern="^(refund|reversal)$")
    reason: str = Field("Simulated refund test", min_length=3, max_length=200)


class SponsorPreviewRequest(SandboxRequest):
    committed_budget_cents: int = Field(..., gt=0, strict=True, le=50_000_000)
    admin_allowance_cents: int = Field(0, ge=0, strict=True, le=5_000_000)
    auto_reversion_consent: bool = False
    currency: str = Field(pattern="^(MYR|USD)$")


class MatchQuoteRequest(SandboxRequest):
    campaign_id: str
    need_id: str
    donor_amount_cents: int = Field(..., gt=0, strict=True, le=10_000_000)


class AdvisoryRequest(SandboxRequest):
    species: str | None = Field(None, pattern="^(Dog|Cat)$")
    age_months: float | None = Field(None, ge=0.0, le=300.0)
    is_mixed_breed: bool | None = None
    is_stray_intake: bool | None = None


class CareRunwayPlanRequest(SandboxRequest):
    """Operator planning inputs: care-runway estimate with operator-supplied daily cost."""

    species: str | None = Field(None, pattern="^(Dog|Cat)$")
    age_months: float | None = Field(None, ge=0.0, le=300.0)
    is_mixed_breed: bool | None = None
    is_neutered: bool | None = None
    intake_type: str | None = Field(None, pattern="^(Stray|Owner_Surrender|Other)$")
    intake_condition: str | None = Field(None, pattern="^(Normal|Injured|Sick_or_Medical|Other)$")
    daily_cost_cents: int = Field(..., gt=0, strict=True, le=1_000_000)
    currency: str = Field(pattern="^(MYR|USD)$")
    scenario: str = Field("typical", pattern="^(typical|conservative)$")
    manual_care_days: int | None = Field(None, ge=1, le=365)


def create_app(
    db_path: Path | None = None, *, session_clock: Callable[[], float] = monotonic,
    session_ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS, max_sessions: int = 24,
    max_sessions_per_client: int = 3, creations_per_client_per_minute: int = 6,
    secure_cookie: bool = False, trust_forwarded_for: bool = False,
    storage_backend: str | None = None,
) -> FastAPI:
    """Create a local sandbox. An optional path supplies a parent for disposable databases.

    ``storage_backend`` defaults to ``sqlite`` (the standalone reference deployment).
    ``cloudflare_do_emulator`` runs each workspace through the Durable Object SQL
    adapter against an in-process emulator; see doc/cloudflare-compatibility-spike.md.
    """
    assert_sandbox_only("sandbox")
    backend = resolve_storage_backend(storage_backend)
    parent = Path(db_path).parent if db_path is not None else None
    if parent is not None:
        parent.mkdir(parents=True, exist_ok=True)
    privacy = PrivacyService()
    intelligence = IntelligenceService()
    # Startup never opens or overwrites a previous shared Phase 1 workspace.
    temp = TemporaryDirectory(prefix="pawdividend-", dir=parent)
    seed = Path(temp.name) / "seed.db"
    try:
        reset_demo_database(seed, intelligence=intelligence, privacy=privacy)
    except Exception:
        temp.cleanup()
        raise

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async def sweep():
            while True:
                await asyncio.sleep(30)
                app.state.workspaces.cleanup()

        sweeper = asyncio.create_task(sweep())
        try:
            yield
        finally:
            sweeper.cancel()
            with suppress(asyncio.CancelledError):
                await sweeper
            app.state.workspaces.close()
            temp.cleanup()

    app = FastAPI(title="PawDividend Sandbox", lifespan=lifespan, docs_url=None,
                  redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def root_index(request: Request):
        return HTMLResponse(
            render_index_html(request),
            headers={"Cache-Control": "no-cache, no-transform"},
        )

    @app.get("/robots.txt")
    def robots_txt():
        body = (
            "User-agent: *\n"
            "Allow: /\n"
            "Disallow: /api/\n"
            "Disallow: /static/demo_images/\n"
            f"Sitemap: {CANONICAL_ORIGIN}/sitemap.xml\n"
        )
        return PlainTextResponse(body, media_type="text/plain")

    @app.get("/sitemap.xml")
    def sitemap_xml():
        body = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"  <url><loc>{CANONICAL_ORIGIN}/</loc><changefreq>weekly</changefreq>"
            "<priority>1.0</priority></url>\n"
            "</urlset>\n"
        )
        return Response(content=body, media_type="application/xml")

    @app.get("/version.json")
    def version_json():
        return JSONResponse(
            {
                "project": "pawdividend",
                "parent_brand": PARENT_BRAND,
                "commit": os.environ.get("PAWDIVIDEND_COMMIT_SHA", "local-uncommitted"),
                "mode": "sandbox_simulated_only",
                "live_fundraising_enabled": LIVE_FUNDRAISING_ENABLED,
            },
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/manifest.json")
    def pwa_manifest():
        return FileResponse(STATIC_DIR / "manifest.json", media_type="application/manifest+json")

    @app.get("/sw.js")
    def service_worker():
        return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")

    @app.get("/api/health")
    def health():
        assert_sandbox_only("sandbox")
        return {"status": "ok", "mode": "sandbox_simulated_only",
                "live_fundraising_enabled": LIVE_FUNDRAISING_ENABLED, "watermark": PROTOTYPE_WATERMARK}

    seed_statements: list[str] | None = None
    if backend == "cloudflare_do_emulator":
        seed_reader = SqliteTransactionAdapter.open(seed)
        try:
            seed_statements = seed_reader.dump_statements()
        finally:
            seed_reader.close()

    def build_workspace(db: Path) -> FastAPI:
        if backend == "sqlite":
            return _workspace_app(db, intelligence, privacy)
        return _workspace_app(
            db, intelligence, privacy,
            storage=DurableObjectSqlAdapter(DurableObjectSqlEmulator()),
            seed_statements=seed_statements,
        )

    gate = SandboxWorkspaces(
        app.router, seed_path=seed, build_app=build_workspace,
        clock=session_clock, ttl_seconds=session_ttl_seconds, max_sessions=max_sessions,
        max_sessions_per_client=max_sessions_per_client,
        creations_per_client_per_minute=creations_per_client_per_minute,
        secure_cookie=secure_cookie, trust_forwarded_for=trust_forwarded_for,
    )
    app.state.workspaces = gate

    def wrap_workspace_dispatch(inner):
        gate.app = inner
        return gate

    # Register the workspace dispatcher first so the header middleware registered below
    # wraps it and every workspace API response carries the hardened header set.
    app.add_middleware(wrap_workspace_dispatch)

    @app.middleware("http")
    async def browser_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
        if request.url.scheme == "https" or forwarded_proto == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.url.path.startswith("/api/"):
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response

    @app.exception_handler(404)
    async def branded_404(request: Request, exc):  # pragma: no cover - exercised via HTTP tests
        if request.url.path.startswith("/api/"):
            return JSONResponse({"detail": "Not found."}, status_code=404)
        return HTMLResponse(render_404_html(request), status_code=404,
                            headers={"Cache-Control": "no-store"})

    return app


_ADVISORY_COMPARATOR: AdoptionOutcomeComparator | None = None


def advisory_comparator() -> AdoptionOutcomeComparator:
    """Share one parsed advisory artifact across workspaces once it is available."""
    global _ADVISORY_COMPARATOR
    if _ADVISORY_COMPARATOR is None or not _ADVISORY_COMPARATOR.available:
        _ADVISORY_COMPARATOR = AdoptionOutcomeComparator()
    return _ADVISORY_COMPARATOR


_CARE_RUNWAY_PLANNER: CareRunwayPlanner | None = None


def care_runway_planner() -> CareRunwayPlanner:
    """Share one parsed care-runway planning artifact across workspaces once available."""
    global _CARE_RUNWAY_PLANNER
    if _CARE_RUNWAY_PLANNER is None or not _CARE_RUNWAY_PLANNER.available:
        _CARE_RUNWAY_PLANNER = CareRunwayPlanner()
    return _CARE_RUNWAY_PLANNER


def _workspace_app(
    target_db: Path, intel_service: IntelligenceService, privacy_service: PrivacyService,
    *, storage: Any = None, seed_statements: list[str] | None = None,
) -> FastAPI:
    """Build one workspace app over the storage port.

    Default: standalone SQLite file. Spike: a caller-supplied adapter (Durable Object
    SQL) seeded from portable statements instead of a copied database file.
    """
    if storage is None:
        conn: Any = SqliteTransactionAdapter.open(target_db)
    else:
        conn = storage
        if seed_statements:
            conn.executescript(seed_statements)
            conn.commit()
    lock = make_lock()
    admin_service = CharityAdminService(conn, lock)
    receipt_service = ReceiptService(conn, lock)
    ledger = AccountingLedger(conn, lock, SimulatedPaymentAdapter(mode="sandbox"), receipt_service)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.conn = conn
    app.state.db_path = target_db
    app.state.lock = lock
    app.state.ledger = ledger

    @app.exception_handler(RequestValidationError)
    async def safe_validation(_request, exc):
        return JSONResponse({"detail": [
            {"loc": list(error["loc"]), "type": error["type"], "msg": error["msg"]}
            for error in exc.errors()
        ]}, status_code=422)

    def _get_user(x_demo_user_id: str | None) -> dict[str, Any] | None:
        if not x_demo_user_id:
            return None
        with lock:
            row = conn.execute(
                "SELECT id, handle, display_name, role, jurisdiction, erased_at, created_at, organization_ids_json FROM users WHERE id = ?",
                (x_demo_user_id,),
            ).fetchone()
        return dict(row) if row else None

    def is_operator(user_id: str | None) -> bool:
        user = _get_user(user_id)
        return bool(user and user["role"] == "charity_operator" and not user["erased_at"])

    app.state.is_operator = is_operator

    def _handle_domain_error(exc: Exception) -> HTTPException:
        if isinstance(exc, AuthorizationError):
            return HTTPException(status_code=403, detail=str(exc))
        if isinstance(exc, (DonorRestrictionError, MatchUnavailableError, LifecycleConflictError)):
            return HTTPException(status_code=409, detail=str(exc))
        if isinstance(exc, LiveFundraisingDisabledError):
            return HTTPException(status_code=423, detail=str(exc))
        if isinstance(exc, (PrivacyViolationError, OrganizationComplianceError, ValueError)):
            return HTTPException(status_code=400, detail=str(exc))
        if (isinstance(exc, sqlite3.IntegrityError) or getattr(exc, "integrity", False)) and "workspace quota" in str(exc):
            return HTTPException(status_code=429, detail="This workspace has reached its record limit.")
        logger.error("Internal sandbox request error (%s)", type(exc).__name__)
        return HTTPException(status_code=500, detail="The sandbox could not complete that request.")

    @app.get("/api/bootstrap")
    def bootstrap(x_demo_user_id: str | None = Header(default="usr_donor_1")) -> dict[str, Any]:
        active_user = _get_user(x_demo_user_id)
        actor = active_user if active_user and not active_user["erased_at"] else None
        role = actor["role"] if actor else None
        is_operator = role == "charity_operator"
        assignments = set(json.loads(actor["organization_ids_json"])) if role == "rescuer" else set()
        with lock:
            users = [dict(r) for r in conn.execute(
                "SELECT id, display_name, role, jurisdiction, erased_at FROM users ORDER BY role, id"
            )]
            orgs = [dict(r) for r in conn.execute("SELECT * FROM organizations ORDER BY id")]
            if not is_operator:
                orgs = [
                    {k: o[k] for k in ("id", "legal_name", "entity_type", "currency", "state_region",
                                        "jurisdiction", "verification_status")}
                    for o in orgs if o["verification_status"] == "verified" or o["id"] in assignments
                ]
            campaigns = [dict(r) for r in conn.execute("SELECT * FROM campaigns ORDER BY created_at DESC, id")]
            needs = []
            for row in conn.execute(NEED_ROUTES + " ORDER BY fn.id"):
                need = dict(row)
                owned = need["organization_id"] in assignments
                visible = need["eligibility_status"] == "approved" and need["route_id"] is not None
                if not (is_operator or owned or visible):
                    continue
                if not (is_operator or owned):
                    for k in ("supporting_doc_ref", "reviewed_by", "completion_note", "created_by_user_id"):
                        need.pop(k, None)
                need["remaining_cents"] = need["target_cents"] - need["funded_cents"]
                need["overlook_rank_score"] = need["welfare_need_score"]
                needs.append(need)
            animals = [
                dict(r) for r in conn.execute(
                    "SELECT id, fictional_name, organization_id, species FROM animals ORDER BY created_at DESC, id"
                ) if is_operator or r["organization_id"] in assignments
            ]
            contribs = [
                dict(r) for r in conn.execute(
                    """SELECT id, campaign_id, donor_user_id, need_id, currency, donor_amount_cents,
                              matched_cents, payment_state, created_at FROM contributions
                       WHERE ? OR donor_user_id = ? ORDER BY created_at DESC LIMIT 40""",
                    (is_operator, actor["id"] if actor else None),
                )
            ]
            receipts = [
                dict(r) for r in conn.execute(
                    """SELECT id, receipt_type, user_id, currency, issued_at FROM receipts
                       WHERE ? OR user_id = ? ORDER BY issued_at DESC LIMIT 40""",
                    (is_operator, actor["id"] if actor else None),
                )
            ]
        return {
            "simulated_only": True, "live_fundraising_enabled": LIVE_FUNDRAISING_ENABLED,
            "watermark": PROTOTYPE_WATERMARK, "active_user": active_user, "users": users,
            "organizations": orgs, "campaigns": campaigns, "needs": needs, "animals": animals,
            "recent_contributions": contribs, "recent_receipts": receipts,
            "reconciliation": ledger.reconcile() if is_operator else None,
        }

    @app.get("/api/needs")
    def list_needs(
        sort: str = Query("welfare_first", pattern="^(welfare_first|overlooked_first|popularity_bias_demo)$"),
        offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100),
    ) -> dict[str, Any]:
        needs = bootstrap(None)["needs"]
        needs.sort(key=lambda x: (-x["welfare_need_score"], x["id"]))
        return {"simulated_only": True, "sort": sort, "needs": needs[offset:offset + limit],
                "total": len(needs)}

    @app.post("/api/sponsor/preview")
    def sponsor_preview(req: SponsorPreviewRequest) -> dict[str, Any]:
        """Show direct grant vs matching vs automatic reversion without unproven uplift claims."""
        b = int(req.committed_budget_cents)
        return {
            "simulated_only": True,
            "currency": req.currency,
            "committed_budget_cents": b,
            "admin_allowance_separated_cents": int(req.admin_allowance_cents),
            "default_match_rule": "Capped 1:1 (no donor-level ML ratio discrimination per EXP-008)",
            "scenarios_comparison": {
                "unconditional_direct_grant_cents": b,
                "matched_1to1_if_50pct_claimed_with_reversion": {
                    "matched_donor_leverage_cents": int(b * 0.50),
                    "reverted_grant_cents": b - int(b * 0.50),
                    "total_reaching_verified_needs_cents": b + int(b * 0.50),
                    "enabled": bool(req.auto_reversion_consent),
                },
                "matched_1to1_if_50pct_claimed_without_reversion": {
                    "matched_donor_leverage_cents": int(b * 0.50),
                    "retained_unspent_cents": b - int(b * 0.50),
                    "total_reaching_verified_needs_cents": int(b * 0.50) * 2,
                },
            },
            "evidence_disclaimer": (
                "Earlier simulated experiment EXP-008 found no statistically significant gain from targeting donors by "
                "model score compared with a fixed 1:1 rule. These totals assume the stated matching uptake and enough "
                "approved needs; real donor response has not been measured because this is a simulation."
            ),
        }

    @app.post("/api/sponsor/campaigns")
    def create_sponsor_campaign(
        req: CampaignCreateRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            cmp_row = ledger.create_campaign(
                sponsor_user=user,  # type: ignore[arg-type]
                sponsor_org_name=req.sponsor_org_name,
                title=req.title,
                currency=req.currency,
                jurisdiction_scope=req.jurisdiction_scope,
                eligible_states=req.eligible_states,
                eligible_categories=req.eligible_categories,
                max_match_per_contrib_cents=req.max_match_per_contrib_cents,
                committed_budget_cents=req.committed_budget_cents,
                admin_allowance_cents=req.admin_allowance_cents,
                auto_reversion_consent=req.auto_reversion_consent,
                settle_immediately=req.settle_immediately,
                duration_days=req.duration_days,
            )
            return {"simulated_only": True, "campaign": cmp_row}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/donor/contribute")
    def donor_contribute(
        req: ContributionRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            res = ledger.process_contribution(
                donor_user=user,  # type: ignore[arg-type]
                campaign_id=req.campaign_id,
                need_id=req.need_id,
                donor_amount_cents=req.donor_amount_cents,
                currency=req.currency,
                idempotency_key=req.idempotency_key,
                payment_outcome=req.payment_outcome,
                require_match=req.require_match,
            )
            return {"simulated_only": True, **res}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.get("/api/donor/annual-statement/{tax_year}")
    def donor_annual_statement(
        tax_year: int,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = PrivacyService.require_role(
                _get_user(x_demo_user_id),
                {"donor", "sponsor", "charity_operator", "rescuer"},
            )
            return receipt_service.get_annual_statement(user_id=user["id"], tax_year=tax_year)
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/rescuer/animals")
    def rescuer_create_animal(
        req: AnimalCreateRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = PrivacyService.require_role(
                _get_user(x_demo_user_id), {"rescuer", "charity_operator"}
            )
            PrivacyService.validate_no_prohibited_pii(req.model_dump())
            PrivacyService.require_organization(user, req.organization_id)
            img_path = ALLOWED_IMAGES.get(req.image_filename)
            if req.image_filename is not None and img_path is None:
                raise ValueError("Select a bundled synthetic portrait.")

            intel_res = intel_service.score_profile_and_need(
                species=req.species,
                age_months=req.age_months,
                is_mixed_breed=req.is_mixed_breed,
                is_stray_intake=req.is_stray_intake,
                image_path=img_path,
                sterilized_or_vaccinated=req.sterilized_or_vaccinated,
            )
            aid = f"anm_{uuid.uuid4().hex}"
            now = utc_now_iso()
            with lock, conn:
                org = conn.execute(
                    "SELECT id, currency FROM organizations WHERE id = ?", (req.organization_id,)
                ).fetchone()
                if org is None:
                    raise ValueError(f"Organization not found: {req.organization_id}")
                conn.execute(
                    """
                    INSERT INTO animals (
                        id, organization_id, created_by_user_id, fictional_name, species, age_months,
                        is_mixed_breed, is_stray_intake, sterilized_or_vaccinated,
                        state_region, bio_summary, image_filename, intelligence_json, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        aid,
                        req.organization_id,
                        user["id"],
                        req.fictional_name,
                        req.species,
                        req.age_months,
                        None if req.is_mixed_breed is None else (1 if req.is_mixed_breed else 0),
                        None if req.is_stray_intake is None else int(req.is_stray_intake),
                        1 if req.sterilized_or_vaccinated else 0,
                        req.state_region,
                        req.bio_summary,
                        req.image_filename if img_path else None,
                        json.dumps(intel_res, sort_keys=True),
                        now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO audit_log (actor_user_id, actor_role, action, target_type, target_id, details_json, created_at)
                    VALUES (?, ?, 'animal_created', 'animal', ?, ?, ?)
                    """,
                    (
                        user["id"],
                        user["role"],
                        aid,
                        json.dumps({"fictional_name": req.fictional_name}),
                        now,
                    ),
                )
                conn.commit()
                row = dict(conn.execute("SELECT * FROM animals WHERE id = ?", (aid,)).fetchone())
            row["intelligence"] = intel_res
            advisory = advisory_comparator().score(
                species=req.species, age_months=req.age_months,
                is_mixed_breed=req.is_mixed_breed, is_stray_intake=req.is_stray_intake,
            )
            return {"simulated_only": True, "animal": row, "advisory_comparator": advisory}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/rescuer/needs")
    def rescuer_submit_need(
        req: NeedCreateRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = PrivacyService.require_role(
                _get_user(x_demo_user_id), {"rescuer", "charity_operator"}
            )
            PrivacyService.validate_no_prohibited_pii(req.model_dump())
            PrivacyService.require_organization(user, req.organization_id)
            nid = f"need_{uuid.uuid4().hex}"
            now = utc_now_iso()
            welfare = intel_service.evaluate_documented_welfare_need(
                expense_category=req.category,
                target_cents=req.target_cents,
                urgency_tier=req.urgency_tier,
                has_supporting_doc=req.has_supporting_doc,
                sterilized_or_vaccinated=True,
            )
            with lock, conn:
                org = conn.execute(
                    "SELECT id, currency FROM organizations WHERE id = ?", (req.organization_id,)
                ).fetchone()
                if org is None:
                    raise ValueError(f"Organization not found: {req.organization_id}")
                if org["currency"] != req.currency:
                    raise DonorRestrictionError("Need currency must match its organization.")
                if req.need_scope == "animal_specific":
                    animal = conn.execute("SELECT organization_id FROM animals WHERE id = ?", (req.animal_id,)).fetchone()
                    if animal is None or animal["organization_id"] != req.organization_id:
                        raise ValueError("Select an animal belonging to the chosen organization.")
                elif req.animal_id:
                    raise ValueError("Shared shelter needs do not select an individual animal.")

                conn.execute(
                    """
                    INSERT INTO funding_needs (
                        id, animal_id, organization_id, created_by_user_id, need_scope, category, title, currency,
                        target_cents, funded_cents, urgency_tier, has_supporting_doc,
                        supporting_doc_ref, welfare_need_score, eligibility_status,
                        reviewed_by, reviewed_at, completion_status, completion_note, completed_at, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, 'pending_review', NULL, NULL, 'open', '', NULL, ?)
                    """,
                    (
                        nid,
                        req.animal_id if req.need_scope == "animal_specific" else None,
                        req.organization_id,
                        user["id"],
                        req.need_scope,
                        req.category,
                        req.title,
                        req.currency,
                        req.target_cents,
                        req.urgency_tier,
                        1 if req.has_supporting_doc else 0,
                        req.supporting_doc_ref,
                        welfare["documented_welfare_need_score"],
                        now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO audit_log (actor_user_id, actor_role, action, target_type, target_id, details_json, created_at)
                    VALUES (?, ?, 'need_submitted_pending_review', 'funding_need', ?, ?, ?)
                    """,
                    (user["id"], user["role"], nid, json.dumps({"title": req.title}), now),
                )
                conn.commit()
                row = dict(conn.execute("SELECT * FROM funding_needs WHERE id = ?", (nid,)).fetchone())
            return {"simulated_only": True, "need": row, "welfare_diagnostics": welfare}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/rescuer/needs/{need_id}/complete")
    def rescuer_complete_need(
        need_id: str,
        req: NeedCompletionRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            row = admin_service.record_need_completion(
                need_id=need_id, actor_user=user, completion_note=req.completion_note  # type: ignore[arg-type]
            )
            return {"simulated_only": True, "need": row}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/operator/organizations")
    def operator_create_org(
        req: OrganizationCreateRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            PrivacyService.require_role(_get_user(x_demo_user_id), {"charity_operator"})
            org = admin_service.create_organization(
                legal_name=req.legal_name,
                entity_type=req.entity_type,
                jurisdiction=req.jurisdiction,
                currency=req.currency,
                registration_type=req.registration_type,
                registration_number=req.registration_number,
                tax_status=req.tax_status,
                state_region=req.state_region,
                supporting_evidence_note=req.supporting_evidence_note,
                administering_charity_id=req.administering_charity_id,
            )
            return {"simulated_only": True, "organization": org}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/operator/organizations/{org_id}/verify")
    def operator_verify_org(
        org_id: str,
        req: OrganizationVerifyRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            org = admin_service.verify_organization(
                org_id=org_id,
                operator_user=user,  # type: ignore[arg-type]
                status=req.status,
                evidence_note=req.evidence_note,
                enable_official_tax_receipts=req.enable_official_tax_receipts,
            )
            return {"simulated_only": True, "organization": org}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/operator/needs/{need_id}/review")
    def operator_review_need(
        need_id: str,
        req: NeedReviewRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            need = admin_service.review_funding_need(
                need_id=need_id, operator_user=user, decision=req.decision, note=req.note  # type: ignore[arg-type]
            )
            return {"simulated_only": True, "need": need}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/operator/campaigns/{campaign_id}/expire-settle")
    def operator_expire_campaign(
        campaign_id: str,
        req: ExpireSettleRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            res = ledger.expire_and_settle_campaign(
                campaign_id=campaign_id,
                operator_user=user,  # type: ignore[arg-type]
                grant_authorized=req.grant_authorized,
                early_close_reason=req.early_close_reason,
            )
            return {"simulated_only": True, **res}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/operator/contributions/{contribution_id}/refund-or-reverse")
    def operator_refund_reverse(
        contribution_id: str,
        req: RefundReversalRequest,
        x_demo_user_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        try:
            user = _get_user(x_demo_user_id)
            res = ledger.refund_or_reverse_contribution(
                contribution_id=contribution_id,
                operator_user=user,  # type: ignore[arg-type]
                kind=req.kind,
                reason=req.reason,
            )
            return {"simulated_only": True, **res}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.get("/api/operator/reconcile")
    def operator_reconcile(x_demo_user_id: str | None = Header(default=None)) -> dict[str, Any]:
        try:
            PrivacyService.require_role(
                _get_user(x_demo_user_id), {"charity_operator"}
            )
            return {"simulated_only": True, **ledger.reconcile()}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.get("/api/operator/audit-log")
    def operator_audit_log(x_demo_user_id: str | None = Header(default=None)) -> dict[str, Any]:
        try:
            PrivacyService.require_role(_get_user(x_demo_user_id), {"charity_operator"})
            with lock:
                logs = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM audit_log ORDER BY id DESC LIMIT 80"
                    ).fetchall()
                ]
            return {"simulated_only": True, "audit_log": logs}
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.get("/api/operator/export/csv")
    def operator_export_csv(x_demo_user_id: str | None = Header(default=None)) -> PlainTextResponse:
        try:
            PrivacyService.require_role(_get_user(x_demo_user_id), {"charity_operator"})
            return PlainTextResponse(
                receipt_service.export_ledger_csv(),
                media_type="text/csv",
                headers={"Content-Disposition": "attachment; filename=pawdividend_simulated_ledger.csv"},
            )
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.get("/api/operator/export/json")
    def operator_export_json(x_demo_user_id: str | None = Header(default=None)) -> JSONResponse:
        try:
            PrivacyService.require_role(_get_user(x_demo_user_id), {"charity_operator"})
            return JSONResponse(receipt_service.export_accounting_json())
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.get("/api/research/allocation-compare")
    def research_allocation_compare(
        budget_pct: float = Query(0.40, ge=0.10, le=0.90),
        pareto_lambda: float = Query(0.50, ge=0.0, le=1.0),
        cohort: str = Query("baseline_correlated"),
        donor_elasticity_mult: float = Query(1.0, ge=0.4, le=1.2),
    ) -> dict[str, Any]:
        try:
            items = generate_independent_synthetic_cohort(
                n_listings=240, n_rescuers=28, regime=cohort, seed=GLOBAL_SEED + 100
            )
        except ValueError:
            raise HTTPException(status_code=422, detail="Unknown synthetic allocation cohort.") from None

        comparison = compare_all_policies(
            items,
            budget_pct=budget_pct,
            pareto_lambda=pareto_lambda,
            hybrid_elasticity_multiplier=donor_elasticity_mult,
        )
        evidence_path = ARTIFACTS_PUBLIC_DIR / "phase2b_resources_and_economics.json"
        evidence = load_json(evidence_path) if evidence_path.exists() else None
        return {
            "simulated_only": True,
            "comparison": {**comparison, "currency": "USD", "evidence_type": "synthetic"},
            "economics_and_benchmarks": {
                key: evidence[key] for key in ("observed_local_workspace", "estimated_economics")
            } if evidence else None,
        }

    @app.get("/api/privacy/export")
    def privacy_export(x_demo_user_id: str | None = Header(default=None)) -> dict[str, Any]:
        try:
            user = PrivacyService.require_role(
                _get_user(x_demo_user_id), {"donor", "rescuer", "sponsor", "charity_operator"}
            )
            with lock:
                user_full = dict(
                    conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
                )
                contribs = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM contributions WHERE donor_user_id = ?", (user["id"],)
                    ).fetchall()
                ]
                rcpts = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM receipts WHERE user_id = ?", (user["id"],)
                    ).fetchall()
                ]
                animals = [dict(r) for r in conn.execute(
                    "SELECT * FROM animals WHERE created_by_user_id = ?", (user["id"],)
                )]
                needs = [dict(r) for r in conn.execute(
                    "SELECT * FROM funding_needs WHERE created_by_user_id = ?", (user["id"],)
                )]
            user_full["decrypted_contact_ref"] = privacy_service.decrypt_metadata(
                user_full.pop("encrypted_contact", "")
            )
            return {
                "simulated_only": True,
                "retention_policy": PrivacyService.get_retention_policy(),
                "profile": user_full,
                "contributions": contribs,
                "receipts": rcpts,
                "animal_submissions": animals,
                "need_submissions": needs,
            }
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/privacy/erase")
    def privacy_erase(x_demo_user_id: str | None = Header(default=None)) -> dict[str, Any]:
        """Erase the fictional profile contact and retain linkable accounting history."""
        try:
            user = PrivacyService.require_role(
                _get_user(x_demo_user_id), {"donor", "rescuer", "sponsor", "charity_operator"}
            )
            now = utc_now_iso()
            anon_label = f"ERASED_USER_{user['id'][-4:].upper()}"
            with lock, conn:
                conn.execute(
                    """
                    UPDATE users
                    SET handle = ?, display_name = ?, encrypted_contact = '', erased_at = ?
                    WHERE id = ?
                    """,
                    (anon_label.lower(), anon_label, now, user["id"]),
                )
                conn.execute(
                    """
                    INSERT INTO audit_log (actor_user_id, actor_role, action, target_type, target_id, details_json, created_at)
                    VALUES (?, ?, 'user_erased_ledger_preserved', 'user', ?, ?, ?)
                    """,
                    (user["id"], user["role"], user["id"], json.dumps({"anonymized_to": anon_label}), now),
                )
                conn.commit()
            return {
                "status": "erased_profile_preserved_financial_ledger",
                "anonymized_label": anon_label,
                "erased_at": now,
            }
        except Exception as exc:
            raise _handle_domain_error(exc)

    @app.post("/api/advisory/adoption-comparator")
    def advisory_endpoint(req: AdvisoryRequest) -> dict[str, Any]:
        """Advisory research comparator. Never used for eligibility, funding or ranking."""
        return {
            "simulated_only": True,
            **advisory_comparator().score(
                species=req.species, age_months=req.age_months,
                is_mixed_breed=req.is_mixed_breed, is_stray_intake=req.is_stray_intake,
            ),
        }

    @app.post("/api/research/care-runway")
    def care_runway_endpoint(req: CareRunwayPlanRequest) -> dict[str, Any]:
        """Care runway and target planning estimate (Phase 6B Care Runway Planner).

        Planning suggestion only: the operator supplies the daily cost and may edit or
        override the suggested target. This endpoint never writes money, never changes
        eligibility/priority/ranking and never guarantees fundraising coverage.
        """
        return {
            "simulated_only": True,
            **care_runway_planner().score(
                species=req.species, age_months=req.age_months,
                is_mixed_breed=req.is_mixed_breed, is_neutered=req.is_neutered,
                intake_type=req.intake_type, intake_condition=req.intake_condition,
                daily_cost_cents=req.daily_cost_cents, currency=req.currency,
                scenario=req.scenario, manual_care_days=req.manual_care_days,
            ),
        }

    @app.get("/api/research/sustainability")
    def sustainability_endpoint() -> dict[str, Any]:
        return {"simulated_only": True, **sustainability_model()}

    @app.get("/api/integration/v1/manifest")
    def integration_manifest() -> dict[str, Any]:
        """Documented reuse surface for other organizations (no funding authority implied)."""
        return {
            "schema": "pawdividend.integration.v1",
            "engine": "PawDividend sandbox",
            "license": {"code": "MIT", "documentation": "CC BY 4.0"},
            "simulated_only": True,
            "live_fundraising_enabled": LIVE_FUNDRAISING_ENABLED,
            "capabilities": [
                "designated_need_gifts", "capped_1to1_matching", "consented_reversion",
                "restricted_fund_ledger", "reconciliation", "match_quote",
                "advisory_austin_comparator", "care_runway_planner",
                "documented_welfare_ranking",
            ],
            "invariants": [
                "one currency per organization, need, campaign and posting",
                "half-open UTC match window enforced inside the settlement transaction",
                "verified beneficiary route snapshot on every contribution and posting",
                "every minor unit of a terminal campaign has a recorded disposition",
                "official and tax-deductible receipt flags constrained to zero in SQLite",
            ],
            "endpoints": {
                "manifest": "/api/integration/v1/manifest",
                "match_quote": "/api/integration/v1/match-quote",
                "advisory_comparator": "/api/advisory/adoption-comparator",
                "care_runway_planner": "/api/research/care-runway",
                "sustainability_model": "/api/research/sustainability",
                "reconcile": "/api/operator/reconcile",
            },
            "advisory": {
                "available": advisory_comparator().available,
                "funding_coupling": "none",
                "artifact": "austin_advisory_adoption_30d.json",
            },
            "care_runway": {
                "available": care_runway_planner().available,
                "funding_coupling": "none",
                "operator_override": True,
                "artifact": "care_runway_release_v1.json",
            },
            "documentation": "doc/integration-guide.md",
        }

    @app.post("/api/integration/v1/match-quote")
    def integration_quote(req: MatchQuoteRequest) -> dict[str, Any]:
        try:
            return {"simulated_only": True, **ledger.quote_match(
                campaign_id=req.campaign_id, need_id=req.need_id,
                donor_amount_cents=req.donor_amount_cents,
            )}
        except Exception as exc:
            raise _handle_domain_error(exc)

    return app
