"""Privacy minimization, Fernet encryption, RBAC, and retention-aware erasure controls."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from cryptography.fernet import Fernet

from pawdividend.config import DEFAULT_RETENTION_DAYS, VALID_ROLES

PROHIBITED_PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("us_ssn_like", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("my_nric_like", re.compile(r"\b\d{6}-\d{2}-\d{4}\b")),
    ("payment_card_like", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
)


class PrivacyViolationError(ValueError):
    """Raised when prohibited government ID, bank, or card inputs are submitted."""


class AuthorizationError(PermissionError):
    """Raised when a user lacks role permissions for an action."""


class PrivacyService:
    """Handles contact AEAD encryption, PII rejection, RBAC, export, and retention-aware erasure."""

    def __init__(self, fernet_key: bytes | None = None) -> None:
        if fernet_key is None:
            env_key = os.environ.get("PAWDIVIDEND_DEV_FERNET_KEY")
            if env_key:
                fernet_key = env_key.encode("utf-8")
            else:
                fernet_key = Fernet.generate_key()
        self._fernet = Fernet(fernet_key)

    @staticmethod
    def validate_no_prohibited_pii(payload: dict[str, Any]) -> None:
        """Block SSN/ITIN/NRIC/MyKad/payment-card fields and sensitive pattern matches."""
        forbidden_keys = {
            "ssn",
            "itin",
            "tin",
            "nric",
            "mykad",
            "passport_number",
            "card_number",
            "cvv",
            "bank_account",
            "routing_number",
        }
        for k, v in payload.items():
            if str(k).lower() in forbidden_keys and v:
                raise PrivacyViolationError(
                    f"Prohibited field '{k}' rejected: real tax IDs, NRIC, and payment credentials are forbidden in Phase 1."
                )
            if isinstance(v, str) and v.strip():
                for pat_name, pat in PROHIBITED_PII_PATTERNS:
                    if pat.search(v):
                        raise PrivacyViolationError(
                            f"Input in '{k}' matches prohibited sensitive pattern ({pat_name}). Use fictional identifiers only."
                        )

    def encrypt_metadata(self, plain_text: str) -> str:
        """Encrypt representative/contact metadata using Fernet AEAD."""
        return self._fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")

    def decrypt_metadata(self, cipher_text: str) -> str:
        """Decrypt representative/contact metadata when authorized."""
        if not cipher_text:
            return ""
        return self._fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")

    @staticmethod
    def require_role(user_row: dict[str, Any] | None, allowed_roles: set[str] | tuple[str, ...]) -> dict[str, Any]:
        """Enforce RBAC role checks across API actions."""
        if user_row is None:
            raise AuthorizationError("Authentication header X-Demo-User-Id is missing or invalid.")
        role = str(user_row.get("role", ""))
        if role not in VALID_ROLES or role not in allowed_roles:
            raise AuthorizationError(
                f"Role '{role}' is not authorized for this action (requires one of {sorted(allowed_roles)})."
            )
        if user_row.get("erased_at"):
            raise AuthorizationError("Account has been anonymized/erased.")
        return user_row

    @staticmethod
    def require_organization(user: dict[str, Any], organization_id: str) -> None:
        if user["role"] != "charity_operator" and organization_id not in json.loads(user["organization_ids_json"]):
            raise AuthorizationError("This fictional participant cannot manage that organization.")

    @staticmethod
    def get_retention_policy(days: int = DEFAULT_RETENTION_DAYS) -> dict[str, Any]:
        return {
            "retention_days": int(days),
            "accounting_rows_immutable": True,
            "erasure_strategy": "anonymize_profile_preserve_immutable_ledger",
        }
