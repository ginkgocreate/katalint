"""HTTP-facing checkout handler.

The discount arithmetic below lives inline in the handler, which is why none
of it has unit tests: the only way to reach it is through `checkout()`.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from repositories.carts import CartRepository
from services.checkout import CheckoutService

TAX_RATE = Decimal("0.10")


def checkout(
    cart_id: str,
    discounts: list[dict[str, Any]],
    idempotency_key: str,
    cart_repo: CartRepository,
    checkout_service: CheckoutService,
) -> dict[str, Any]:
    """Price a cart and record the checkout.

    Returns a response body with the subtotal, the discounted amount, the tax,
    and the total. All money values are Decimals quantized to 2 decimal places.
    """
    previous = checkout_service.lookup_idempotent(idempotency_key)
    if previous is not None:
        return {"status": "duplicate", **previous}

    cart = cart_repo.get(cart_id)

    subtotal = Decimal("0")
    for line in cart["lines"]:
        subtotal += Decimal(str(line["unit_price"])) * Decimal(str(line["quantity"]))

    discounted = subtotal
    for discount in discounts:
        kind = discount["kind"]
        value = Decimal(str(discount["value"]))
        if kind == "percentage":
            discounted -= discounted * (value / Decimal("100"))
        elif kind == "fixed":
            discounted -= value
        else:
            raise ValueError(f"unknown discount kind: {kind!r}")

    if discounted < 0:
        discounted = Decimal("0")

    subtotal = _money(subtotal)
    discounted = _money(discounted)
    tax = _money(discounted * TAX_RATE)
    total = _money(discounted + tax)

    body = {
        "subtotal": subtotal,
        "discounted": discounted,
        "tax": tax,
        "total": total,
    }
    checkout_service.record(idempotency_key, body)
    return {"status": "ok", **body}


def _money(amount: Decimal) -> Decimal:
    """Round to 2 decimal places, half-up. Finance depends on this."""
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
