"""Separated payment adapter interface (simulation-only in Phase 1)."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from pawdividend.config import assert_sandbox_only, validate_currency


@dataclass(frozen=True)
class PaymentEvent:
    """Normalized outcome returned by a PaymentAdapter implementation."""

    gateway_ref: str
    mode: str
    state: str  # authorized_payment | settled_payment | failed | canceled | refunded | reversed
    amount_cents: int
    currency: str
    simulated: bool
    message: str


class PaymentAdapter(ABC):
    """Abstract gateway interface kept strictly separated from accounting and charity administration."""

    @abstractmethod
    def authorize(self, amount_cents: int, currency: str, reference: str) -> PaymentEvent:
        """Authorize a simulated or future payment method."""

    @abstractmethod
    def settle(
        self,
        amount_cents: int,
        currency: str,
        reference: str,
        outcome: str = "settled",
    ) -> PaymentEvent:
        """Settle, fail, or cancel a contribution attempt."""

    @abstractmethod
    def refund_or_reverse(
        self, original_ref: str, amount_cents: int, currency: str, kind: str = "refund"
    ) -> PaymentEvent:
        """Process a simulated refund or payment reversal."""


class SimulatedPaymentAdapter(PaymentAdapter):
    """Sandbox-only payment adapter refusing live keys or non-sandbox configurations."""

    def __init__(self, mode: str = "sandbox", api_key: str | None = None) -> None:
        assert_sandbox_only(mode)
        if api_key and any(tok in api_key.lower() for tok in ("live", "pk_live", "sk_live")):
            raise ValueError(
                "Live payment credentials are strictly prohibited inside SimulatedPaymentAdapter."
            )
        self.mode = mode

    def authorize(self, amount_cents: int, currency: str, reference: str) -> PaymentEvent:
        assert_sandbox_only(self.mode)
        currency = validate_currency(currency)
        if amount_cents <= 0:
            return PaymentEvent(
                gateway_ref=f"SIM-AUTH-ERR-{uuid.uuid4().hex[:8].upper()}",
                mode=self.mode,
                state="failed",
                amount_cents=amount_cents,
                currency=currency,
                simulated=True,
                message="Simulated authorization rejected non-positive amount.",
            )
        return PaymentEvent(
            gateway_ref=f"SIM-AUTH-{reference[:10]}-{uuid.uuid4().hex[:6].upper()}",
            mode=self.mode,
            state="authorized_payment",
            amount_cents=amount_cents,
            currency=currency,
            simulated=True,
            message="Simulated payment authorized (sandbox only; zero real funds moved).",
        )

    def settle(
        self,
        amount_cents: int,
        currency: str,
        reference: str,
        outcome: str = "settled",
    ) -> PaymentEvent:
        assert_sandbox_only(self.mode)
        currency = validate_currency(currency)
        if outcome not in {"settled", "failed", "canceled"}:
            raise ValueError("Unsupported simulated payment outcome.")
        if amount_cents <= 0 or outcome == "failed":
            return PaymentEvent(
                gateway_ref=f"SIM-FAIL-{uuid.uuid4().hex[:8].upper()}",
                mode=self.mode,
                state="failed",
                amount_cents=amount_cents,
                currency=currency,
                simulated=True,
                message="Simulated payment declined cleanly; zero charitable funds settled.",
            )
        if outcome == "canceled":
            return PaymentEvent(
                gateway_ref=f"SIM-CNCL-{uuid.uuid4().hex[:8].upper()}",
                mode=self.mode,
                state="canceled",
                amount_cents=amount_cents,
                currency=currency,
                simulated=True,
                message="Simulated checkout canceled by donor before settlement.",
            )
        return PaymentEvent(
            gateway_ref=f"SIM-PAY-{uuid.uuid4().hex[:10].upper()}",
            mode=self.mode,
            state="settled_payment",
            amount_cents=amount_cents,
            currency=currency,
            simulated=True,
            message="Simulated sandbox settlement complete (reconciliation test entry).",
        )

    def refund_or_reverse(
        self, original_ref: str, amount_cents: int, currency: str, kind: str = "refund"
    ) -> PaymentEvent:
        assert_sandbox_only(self.mode)
        currency = validate_currency(currency)
        if kind not in {"refund", "reversal"} or amount_cents <= 0:
            raise ValueError("Invalid simulated correction.")
        state = "reversed" if kind == "reversal" else "refunded"
        return PaymentEvent(
            gateway_ref=f"SIM-REV-{uuid.uuid4().hex[:8].upper()}",
            mode=self.mode,
            state=state,
            amount_cents=amount_cents,
            currency=currency,
            simulated=True,
            message=f"Simulated {state} processed against {original_ref}.",
        )
