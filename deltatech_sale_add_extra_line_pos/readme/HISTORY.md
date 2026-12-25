## 19.0.1.1.1 (2026-12-25)

- [FIX] after a product is added, its line stays selected. The extra line was
  left selected, so the quantity typed next changed the extra line: 1 drink and
  3 deposits instead of 3 and 3. Refs #4891
- Reload the open POS sessions after the update.

## 19.0.1.1.0 (2026-12-24)

- [IMP] a refund started from a receipt brings the extra line together with its product: when the cashier sets the quantity to return, the quantity of the extra line is filled in, also for a partial return, for a second return of the same receipt and for several products with the same extra product. The cashier can still change it. Taking a product out of the return order takes its extra line out too. Fixes #4881
- [FIX] POSEXTRA-004: a line of the extra product added by the cashier (for example empty bottles brought back, with a negative quantity) keeps its quantity. It was taken for the generated line and overwritten at the next change of a product, or merged with it. Fixes #4882
- New technical field `is_extra_line` on the POS order line, set on the generated line. A migration flags the extra lines of the existing receipts, based on the current configuration of the products.
- Reload the open POS sessions after the update.

## 19.0.1.0.6 (2026-12-10)

- Description: a note explains that the "In-App Purchases" label on the Apps Store comes from the standard Point of Sale module, not from this module.

## 19.0.1.0.5 (2026-10-22)

- Listed on Odoo Apps as *POS Auto Extra Lines* (was *POS Add Extra Line*). The technical name `deltatech_sale_add_extra_line_pos` does not change.

## 19.0.1.0.4

- [FIX] POSEXTRA-001: no extra line is added when the main product is not
  added (configurator, lot or weight popup cancelled, refund constraint).
- [FIX] POSEXTRA-002: removing a main line updates its extra line, and removes
  it when no other line asks for that extra product.
- [FIX] POSEXTRA-003: the first extra line takes its quantity from the lines
  the order actually holds (weighed, negative in a return preset, merged with
  an existing line), not from the requested quantity.
- Tests: POS tours for the three cases.

## 19.0.1.0.3

- Tests: a POS tour checks that the extra line is added with the configured
  quantity multiplier and follows the main line quantity; the previous test
  class had no test method, so nothing ran.

## 19.0.1.0.2

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.1

- [FIX] the extra line is added again in the POS. Since 19.0 the point of sale
  builds a line from `vals.product_tmpl_id` and no longer from `vals.product_id`,
  so the patch read an undefined product and silently skipped the extra line -
  the SGR deposit product was never added to the receipt. The template is now
  read from either key, and the extra line is requested with the template as
  well, which 19.0 requires
