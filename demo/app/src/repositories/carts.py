"""Cart repository.

The API layer must not import this module directly in new code; it is passed
in so tests can substitute a fake.
"""

from __future__ import annotations

from typing import Any


class CartRepository:
    """Reads carts. Backed by an in-memory dict in tests."""

    def __init__(self, carts: dict[str, dict[str, Any]] | None = None) -> None:
        self._carts = carts or {}

    def get(self, cart_id: str) -> dict[str, Any]:
        """Return a cart by id."""
        try:
            return self._carts[cart_id]
        except KeyError as exc:
            raise LookupError(f"no such cart: {cart_id!r}") from exc

    def put(self, cart_id: str, cart: dict[str, Any]) -> None:
        """Insert or replace a cart."""
        self._carts[cart_id] = cart
