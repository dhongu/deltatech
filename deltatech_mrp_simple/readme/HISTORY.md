## 20.0.1.1.7 (2026-12-25)

- Port of 19.0.1.1.7 (SIMPLE-007): the production button on the sale order raised an
  UnboundLocalError when the simple production linked to the order had been
  deleted but its transfers were still linked. A clear error message is shown
  instead.

## 20.0.1.1.6 (2026-12-25)

- Port of 19.0.1.1.6 (SIMPLE-004): for lines in a unit other than the product unit,
  the quantity prepared for validation was converted twice. The done quantity is now
  expressed in the unit of the move line.
- SIMPLE-005: the result of the automatic validation of the consumption was ignored,
  so a backorder dialog left the components unconsumed while the production was
  marked Done. The confirmation now stops and shows the dialog; after the decision,
  Confirm resumes with the receipt, without creating the pickings again.
- SIMPLE-006: costs and prices ignored the unit of the line. The quantity is converted
  to the product unit, and the consume moves are valued at the cost per unit of the line.

## 20.0.1.1.5 (2026-11-06)

- Port of 19.0.1.1.4 (SIMPLE-003): the receipt moves of a simple production are valued
  at the allocated *Unit Price* (`stock.move._get_value_from_production`), not at the
  current cost of the product. The module now depends on `stock_account`.
- Two received lines with the same product and unit are merged into one move at their
  weighted average price.
- The limitation is removed from the description.

## 20.0.1.1.4 (2026-11-03)

- Description rewritten from the code: the zero-cost system parameter is
  `deltatech_mrp_simple.allow_zero_cost` (it was given as
  `simple_production_allow_zero_cost`); added the menu, the buttons, the
  validation options and the link with the sale order.
- Limitation noted: on 20.0 the receipt is valued by the standard stock
  valuation, not at the computed *Unit Price*.

## 20.0.1.1.3 (2026-10-08)

- Fixed SIMPLE-001: with several received products, each one was valued at the
  whole consumed cost, so the production was valued at a multiple of what was
  consumed. The consumed cost is now split once over the received products, in
  proportion to their standard value (standard price x quantity), or to their
  quantity when none has a standard price; the last line takes the rounding
  difference. A received line without quantity no longer causes a division by
  zero.
- Fixed SIMPLE-002: *Confirm* could be run again on a done simple production
  through RPC or a retried request, creating new consumption and receipt
  transfers and moving the stock a second time. A simple production can now be
  confirmed only once.

## 20.0.1.1.2 (2026-10-01)

- Migration to Odoo 20.0.

## 19.0.1.1.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
