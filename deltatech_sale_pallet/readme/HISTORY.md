## 19.0.1.0.15 (2026-12-22)

- Pallets are computed on the summed quantity of all order lines that share
  the same pallet product, not per line (#4523): 60 + 60 units at 100 per
  pallet now give one pallet. Each line adds its fraction of a pallet
  (quantity / pallet minimum quantity), so products with different minimum
  quantities can share a pallet. When rounding up, several lines below one
  pallet now give one pallet in total instead of one pallet each.

## 19.0.1.0.14 (2026-12-09)

- Fix (#4544): the "Show pallets status" button on the invoice now filters the
  sales analysis on the customer company (commercial entity), not on the
  invoice partner, so pallets are shown also when the invoice goes to a
  separate invoice address of the customer.
- Consultant sheet (readme/FISA_CONSULTANT.md), English usage
  (readme/USAGE.md) and screenshot test, ported from 20.0.

## 19.0.1.0.13 (2026-10-16)

- Fix: pallets are now added to the quotation also when
  `deltatech_sale_add_extra_line` is installed (the two order-line onchanges
  no longer override each other).
- Fix: removing the last product that needs pallets now also removes the
  pallet line added automatically for it (on a confirmed order its quantity
  is set to 0). Pallet lines added by hand are kept.
- Fix: the product "Pallet Price" is refreshed when the product price, the
  pallet product, its price or the minimum quantity per pallet changes.

## 19.0.1.0.12 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.11 (2026-10-01)

- Fix: pallet count was wrong near multiples of the minimum quantity per
  pallet (e.g. 199.5 units at 100 per pallet rounded down to 2, 100.5 units
  rounded up to 1). Rounding down/up now uses floor/ceiling with a tolerance
  based on the `Product Unit` precision.

## 19.0.1.0.10 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.9 (2026-08-15)

- Fix: added the missing `stock` dependency. The tests call
  `stock.quant._update_available_quantity()`, which passed only because other
  addons installed alongside brought `stock` into the database.
