## 19.0.1.0.6 (2026-12-26)

- New hook on the sales order, `_checkout_confirm_allowed`: another module can keep an order as a quotation
  after checkout, for example until the customer confirms it.
- Usage page, demo and consultant sheet, with screenshots.

## 19.0.1.0.5 (2026-11-03)

- Description, summary and banner rewritten after the code: there is no extra review page or
  Confirm button; the order is confirmed automatically on the standard confirmation page,
  including wire transfer and cash on delivery.

## 19.0.1.0.4

- Security: `/shop/confirmation` now respects the amount required for confirmation and the
  required signature, like the standard payment post-processing. The order is confirmed only
  when the qualifying transactions (`done`/`authorized`, or `pending` on an offline provider)
  linked only to this order cover the prepayment amount, and no signature is pending.

## 19.0.1.0.3

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.2

- Security: `/shop/confirmation` no longer confirms any order from the session. The order is
  confirmed only when it is a quotation with a `done`/`authorized` payment transaction, or a
  `pending` one on a provider without online processing (wire transfer, cash on delivery).
  Reloading the page on an already confirmed order no longer raises an error.
