## 20.0.1.0.5 (2026-12-16)

- Fix the "Is ready" check on draft/sent quotations: the quantity of the line is now converted to the stock unit of measure of the product before comparing it with the available stock (Refs #3530).
- Fix the same stock being reused by several lines with the same product: the demand of the lines is cumulated per product (Refs #3531). For the "direct" policy the result is unchanged (one ready line is enough); for "one" every line must fit in what is left.

## 20.0.1.0.4 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.1.0.3 (2026-10-02)

- Migration to Odoo 20.0: the "Available" column on the order lines is now placed before
  the quantity column (`sol_qty`), as the quantity field is no longer a direct child of the
  lines list.
- Fix: the "Is Ready" search filter returned the orders that are *not* ready (the search
  method expected `=` while the ORM sends `in`).
- Tests with assertions for the ready state (quotations and confirmed orders, both picking
  policies), the search filter and the availability text.

## 19.0.1.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
