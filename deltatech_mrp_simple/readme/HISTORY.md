## 19.0.1.1.8 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.1.7 (2026-11-27)

- Fixed SIMPLE-007: the production button on the sale order raised an
  UnboundLocalError when the simple production linked to the order had been
  deleted but its transfers were still linked. A clear error message is shown
  instead.

## 19.0.1.1.6 (2026-11-20)

- Fixed SIMPLE-004: for lines in a unit other than the product unit, the quantity
  prepared for validation was converted twice (2 dozens became 288 units instead
  of 24). The done quantity is now expressed in the unit of the move line.
- Fixed SIMPLE-005: the result of the automatic validation of the consumption was
  ignored, so a backorder dialog left the components unconsumed while the
  production was marked Done and the final product received. The confirmation
  now stops and shows the dialog; after the decision, Confirm resumes with the
  receipt, without creating the pickings again.
- Fixed SIMPLE-006: the costs and prices of the consumed lines, of the final
  product and of the received lines ignored the unit of the line (2 dozens at
  10 per unit cost 20 instead of 240). The quantity is converted to the product
  unit, and the consume moves are valued at the cost per unit of the line.
- Added the consultant sheet, the usage guide and the screenshots (RO and EN).

## 19.0.1.1.5 (2026-11-03)

- Description rewritten from the code: the zero-cost system parameter is
  `deltatech_mrp_simple.allow_zero_cost` (it was given as
  `simple_production_allow_zero_cost`); added the menu, the buttons, the
  validation options and the link with the sale order.

## 19.0.1.1.4 (2026-10-12)

- Fixed SIMPLE-003: the received products were valued at their current product
  cost, not at the cost allocated from the consumed components, so the
  difference went silently into the stock value and the average cost. The
  receipt moves of a simple production are now valued at the allocated unit
  price. The module now depends on `stock_account`.
- Two received lines with the same product and unit are merged into one move at
  their weighted average price, instead of the price of the first line.

## 19.0.1.1.3 (2026-10-08)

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
- The *Compute price* button is hidden after confirmation (the view attribute
  was misspelled).

## 19.0.1.1.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
