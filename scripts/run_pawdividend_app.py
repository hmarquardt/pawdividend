"""Single-command launcher for the PawDividend simulated sandbox PWA."""

from __future__ import annotations

import argparse
import os

import uvicorn

from pawdividend.app import create_app
from pawdividend.config import DEFAULT_SESSION_TTL_SECONDS


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "0").strip().lower() in {"1", "true", "yes"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the PawDividend local sandbox.")
    parser.add_argument("--host", default=os.environ.get("PAWDIVIDEND_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PAWDIVIDEND_PORT", "8000")))
    parser.add_argument("--max-sessions", type=int,
                        default=int(os.environ.get("PAWDIVIDEND_MAX_SESSIONS", "24")))
    parser.add_argument("--max-sessions-per-client", type=int,
                        default=int(os.environ.get("PAWDIVIDEND_MAX_SESSIONS_PER_CLIENT", "3")))
    parser.add_argument("--session-ttl-seconds", type=int,
                        default=int(os.environ.get("PAWDIVIDEND_SESSION_TTL_SECONDS",
                                                    str(DEFAULT_SESSION_TTL_SECONDS))))
    parser.add_argument("--secure-cookies", action="store_true",
                        default=_env_flag("PAWDIVIDEND_SECURE_COOKIES"))
    parser.add_argument("--trust-forwarded-for", action="store_true",
                        default=_env_flag("PAWDIVIDEND_TRUST_FORWARDED_FOR"))
    args = parser.parse_args()
    app = create_app(
        session_ttl_seconds=args.session_ttl_seconds,
        max_sessions=args.max_sessions,
        max_sessions_per_client=args.max_sessions_per_client,
        secure_cookie=args.secure_cookies,
        trust_forwarded_for=args.trust_forwarded_for,
    )
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
