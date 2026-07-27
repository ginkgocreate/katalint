# Pricing and tax

## Order of operations

1. Sum the cart lines to a subtotal (`unit_price * quantity`, unrounded).
2. Apply discounts in the order they are given.
3. Clamp the discounted amount at zero. A discount cannot produce a refund.
4. Round the discounted amount to 2 decimal places.
5. Compute tax from the *rounded* discounted amount.
6. Round tax, then round the total.

Step 5 matters: computing tax from the unrounded amount produces off-by-one-
cent totals that finance will find a month later.

## Discount kinds

| Kind | Meaning |
| --- | --- |
| `percentage` | Reduces the running amount by `value` percent |
| `fixed` | Subtracts `value` from the running amount |

Percentage discounts compound because they apply to the running amount, not
to the original subtotal. Two stacked 10% discounts on 1000 give 810, not 800.

Any other `kind` is a `ValueError`. Do not silently ignore it.

## Rounding

All money values are `Decimal`, quantized to `0.01` with `ROUND_HALF_UP`.

Do not change this without a finance sign-off. `float` is not acceptable
anywhere in this path.

## Fixtures

`tests/fixtures/discount_cases.json` is the shared expectation set. Any change
to pricing behaviour must be reflected there first.
