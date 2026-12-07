"""Checkout service.

Holds the idempotency ledger. Removing the idempotency check here is what
caused the duplicate-charge incident on 2025-11-04.
"""

from __future__ import annotations

from typing import Any


class CheckoutService:
    """Records completed checkouts and guards against duplicate submissions."""

    def __init__(self) -> None:
        self._ledger: dict[str, dict[str, Any]] = {}

    def lookup_idempotent(self, idempotency_key: str) -> dict[str, Any] | None:
        """Return the recorded response for a key, or None if it is new."""
        return self._ledger.get(idempotency_key)

    def record(self, idempotency_key: str, body: dict[str, Any]) -> None:
        """Record a completed checkout against its idempotency key."""
        self._ledger[idempotency_key] = dict(body)
