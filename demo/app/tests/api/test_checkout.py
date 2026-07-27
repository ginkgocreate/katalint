"""End-to-end tests for the checkout handler.

These are the only tests that exercise the discount arithmetic, because the
arithmetic lives inside the handler.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from api.checkout import checkout
from repositories.carts import CartRepository
from services.checkout import CheckoutService

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "discount_cases.json"
CASES = json.loads(FIXTURES.read_text(encoding="utf-8"))


def _run(case, key="key-1"):
    cart_repo = CartRepository({"cart-1": {"lines": case["lines"]}})
    return checkout(
        cart_id="cart-1",
        discounts=case["discounts"],
        idempotency_key=key,
        cart_repo=cart_repo,
        checkout_service=CheckoutService(),
    )


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_discount_cases(case):
    result = _run(case)
    assert result["status"] == "ok"
    for field, expected in case["expected"].items():
        assert result[field] == Decimal(expected), field


def test_unknown_discount_kind_is_rejected():
    case = {"lines": [{"unit_price": "10.00", "quantity": 1}],
            "discounts": [{"kind": "buy-one-get-one", "value": "1"}]}
    with pytest.raises(ValueError):
        _run(case)


def test_repeated_idempotency_key_does_not_charge_twice():
    cart_repo = CartRepository({"cart-1": {"lines": [{"unit_price": "10.00", "quantity": 1}]}})
    service = CheckoutService()
    kwargs = dict(
        cart_id="cart-1",
        discounts=[],
        idempotency_key="key-1",
        cart_repo=cart_repo,
        checkout_service=service,
    )

    first = checkout(**kwargs)
    second = checkout(**kwargs)

    assert first["status"] == "ok"
    assert second["status"] == "duplicate"
    assert second["total"] == first["total"]
