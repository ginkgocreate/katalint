"""Pricing service.

Owns catalogue pricing. Discount handling is not here yet -- it still lives
inline in `api.checkout.checkout()`.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any


class PricingService:
    """Prices cart lines against the catalogue."""

    def line_total(self, line: dict[str, Any]) -> Decimal:
        """Return the undiscounted total for a single cart line."""
        unit_price = Decimal(str(line["unit_price"]))
        quantity = Decimal(str(line["quantity"]))
        return self.money(unit_price * quantity)

    def subtotal(self, lines: list[dict[str, Any]]) -> Decimal:
        """Return the undiscounted subtotal for a list of cart lines."""
        total = Decimal("0")
        for line in lines:
            total += Decimal(str(line["unit_price"])) * Decimal(str(line["quantity"]))
        return self.money(total)

    @staticmethod
    def money(amount: Decimal) -> Decimal:
        """Round to 2 decimal places, half-up."""
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
