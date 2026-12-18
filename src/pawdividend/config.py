"""Configuration, regulatory safety locks, ISO currency helpers, and integer minor-unit helpers."""

from __future__ import annotations

import os
import re
from pathlib import Path

PAWDIVIDEND_DIR: Path = Path(__file__).resolve().parent
PROJECT_ROOT: Path = PAWDIVIDEND_DIR.parents[1]
MODELS_DIR: Path = PAWDIVIDEND_DIR / "models"
STATIC_DIR: Path = PAWDIVIDEND_DIR / "static"
DEMO_IMAGES_DIR: Path = STATIC_DIR / "demo_images"
ONNX_MOBILENET_PATH: Path = (
    PROJECT_ROOT / "artifacts" / "private" / "models" / "mobilenet_v3_large_emb.onnx"
)
AUSTIN_OPEN_MODEL_PATH: Path = MODELS_DIR / "austin_open_adoption_model.json"
# Advisory comparator artifact (public-domain Austin fit, exported for pure-Python scoring).
AUSTIN_ADVISORY_MODEL_PATH: Path = MODELS_DIR / "austin_advisory_adoption_30d.json"
# Phase 6B: multi-shelter care-runway planning artifact (Austin, Long Beach, Louisville).
CARE_RUNWAY_MODEL_PATH: Path = MODELS_DIR / "care_runway_release_v1.json"

# Phase 6B defect fix: static bundled synthetic-portrait allowlist. Cloudflare Python Workers
# serve static assets through the ASSETS binding, so a filesystem glob of DEMO_IMAGES_DIR is
# empty there; the static tuple keeps portrait validation identical in every runtime.
BUNDLED_DEMO_PORTRAITS: tuple[str, ...] = (
    "pet_01_bintang.png", "pet_02_mochi.png", "pet_03_kopi.png", "pet_04_kuih.png",
    "pet_05_durian.png", "pet_06_santan.png", "pet_07_ciku.png", "pet_08_laksa.png",
    "pet_09_teko.png", "pet_10_pandan.png", "pet_11_milo.png", "pet_12_kaya.png",
    "pet_13_serai.png", "pet_14_halia.png", "pet_15_rotiboy.png", "pet_16_kelapa.png",
)

# Brand / canonical origin (Elastic Banana portfolio standard).
PROJECT_NAME: str = "PawDividend"
PARENT_BRAND: str = "Elastic Banana"
CANONICAL_ORIGIN: str = "https://pawdividend.elasticbanana.com"
SOCIAL_CARD_PATH: str = "/static/social-card.png"

# CFLab Analytics (portfolio standard). Inert unless a registered site id is configured.
ANALYTICS_COLLECTOR_ORIGIN: str = "https://analytics.aismallbizguru.com"
ANALYTICS_SITE_ID_ENV: str = "PAWDIVIDEND_ANALYTICS_SITE_ID"
ANALYTICS_SITE_ID_PATTERN = re.compile(r"^as_[A-Za-z0-9]{8,64}$")

# Workspace admission defaults (Phase 2C).
DEFAULT_SESSION_TTL_SECONDS: int = 1800

CONTENT_SECURITY_POLICY: str = (
    "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; "
    "form-action 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
    f"connect-src 'self' {ANALYTICS_COLLECTOR_ORIGIN}; manifest-src 'self'; worker-src 'self'"
)


def analytics_site_id_from_env() -> str:
    """Return a validated CFLab site id or an empty string when analytics stays inert."""
    raw = os.environ.get(ANALYTICS_SITE_ID_ENV, "").strip()
    if not raw or not ANALYTICS_SITE_ID_PATTERN.match(raw):
        return ""
    return raw

# HARD REGULATORY SAFETY LOCK: Live fundraising MUST remain False in prototype.
LIVE_FUNDRAISING_ENABLED: bool = False
# Disable optional private ONNX backbone in public serving by default (PUB-01 / ML-03 / OPS-01).
ENABLE_OPTIONAL_ONNX: bool = False
PROTOTYPE_WATERMARK: str = (
    "SIMULATED PROTOTYPE ACKNOWLEDGMENT — NOT A REGISTERED DONATION AND INVALID FOR TAX FILING"
)
DEFAULT_RETENTION_DAYS: int = 2555  # ~7 years statutory charity/tax audit baseline
DEFAULT_MAX_PER_CONTRIBUTION_MATCH_CENTS: int = 10_000  # e.g. RM 100.00 / $100.00 cap
DEMO_SEED: int = 20261217

SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"MYR", "USD"})
JURISDICTION_DEFAULT_CURRENCY: dict[str, str] = {"MY": "MYR", "US": "USD"}

VALID_ROLES: frozenset[str] = frozenset(
    {"donor", "rescuer", "sponsor", "charity_operator"}
)
VALID_LEDGER_BUCKETS: frozenset[str] = frozenset(
    {"charitable_restricted", "sponsor_match_pool", "platform_operating"}
)


class LiveFundraisingDisabledError(RuntimeError):
    """Raised whenever live payment/tax issuance is attempted while safety lock is active."""


def validate_currency(currency: str) -> str:
    """Validate and normalize an explicit ISO 4217 currency identifier supported by the sandbox."""
    if not isinstance(currency, str):
        raise ValueError("Currency must be an explicit ISO currency string (MYR or USD).")
    code = currency.strip().upper()
    if code not in SUPPORTED_CURRENCIES:
        raise ValueError(
            f"Unsupported ISO currency '{currency}'. Supported currencies: {sorted(SUPPORTED_CURRENCIES)}."
        )
    return code


def assert_sandbox_only(mode: str | None = None) -> None:
    """Enforce that runtime stays strictly in simulation/sandbox mode."""
    env_flag = os.environ.get("PAWDIVIDEND_LIVE_MODE", "0").strip().lower()
    if LIVE_FUNDRAISING_ENABLED or env_flag in {"1", "true", "yes", "live"}:
        raise LiveFundraisingDisabledError(
            "Live fundraising is disabled by mandatory regulatory gate. "
            "Complete doc/live-operation-approval-checklist.md before enabling production."
        )
    if mode is not None and mode != "sandbox":
        raise LiveFundraisingDisabledError(
            f"Adapter mode '{mode}' rejected: only 'sandbox' is authorized in prototype."
        )


def format_minor_units(amount_cents: int, currency: str) -> str:
    """Format integer minor units deterministically for an explicit ISO currency."""
    code = validate_currency(currency)
    sign = "-" if amount_cents < 0 else ""
    abs_val = abs(int(amount_cents))
    prefix = "RM " if code == "MYR" else "$"
    return f"{sign}{prefix}{abs_val // 100:,}.{abs_val % 100:02d}"


# Phase 4.1: the static design-preview marker must never appear in a production build.
STATIC_PREVIEW_MARKER: str = "pawdividend-static-preview"


def index_has_static_preview_marker(html: str) -> bool:
    return STATIC_PREVIEW_MARKER in html
