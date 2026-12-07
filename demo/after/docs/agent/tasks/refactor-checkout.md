---
type: task
id: SHOP-482
---

# Extract the discount calculation out of the checkout handler

## Goal

`src/api/checkout.py` currently computes discounts inline inside the request
handler, which is why the discount logic has no unit tests. Move it into the
service layer without changing behaviour.

## Scope

- `src/api/checkout.py`
- `src/services/pricing.py`
- `tests/services/test_pricing.py`

Do not change the repository layer or the database schema in this task.

## Acceptance Criteria

- `src/api/checkout.py` no longer contains discount arithmetic; it calls
  `PricingService.apply_discounts()`.
- `PricingService.apply_discounts()` returns the same totals as the current
  handler for every case in `tests/fixtures/discount_cases.json`.
- Tax rounding behaviour is unchanged (half-up at 2 decimal places).
- New unit tests cover the percentage, fixed-amount, and stacked-discount
  cases.

## Verification

- `pytest -q tests/services/test_pricing.py`
- `make test`
- `make lint`

## Out of scope

- Renaming existing public functions
- Any change to the idempotency key check
