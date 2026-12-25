## 20.0.0.0.8 (2026-12-25)

- Documentation: the screenshot of the confirmed order explains the *M:* and *M%:* labels with a hint.

## 20.0.0.0.7 (2026-12-25)

- Fix: a kit inside a kit is priced from its own components, not from the cost on its product card.
- Fix (FIFO and average cost): a confirmed kit keeps the cost of its components until it is delivered. Odoo took the cost on the product card of the kit as soon as the order was confirmed. At standard cost the cost of the quotation is kept, as before.
- A partially delivered kit combines the cost of the delivery with the current cost of the components still to deliver; an entirely delivered kit keeps the cost of the delivery.
- `sale_stock_margin` and `sale_mrp` are declared dependencies; they were already installed automatically with this module.
- Documentation: screenshots of the kit bill of materials and of the order lines in the consultant sheet.

## 20.0.0.0.6 (2026-12-22)

- Tests: the kit tests also pass when *Auto Reorder Rule* is installed in the same database.

## 20.0.0.0.5 (2026-12-03)

- Fix: the template-level fallback for the kit bill no longer picks a bill
  dedicated to another variant of the same template; only bills without a
  specific variant are used (#3394).

## 20.0.0.0.4 (2026-10-22)

- Listed on Odoo Apps as *Kit Price on Sale Orders* (was *Kit Price*). The technical name `deltatech_kit_price` does not change.

## 19.0.0.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.0.0.2 (2026-08-15)

- Fix: added the missing `mrp_account` dependency. `_compute_purchase_price()`
  calls `product.product._compute_bom_price()`, which is defined in
  `mrp_account`. Since `mrp_account` is `auto_install` and Odoo 19 test
  databases are built with `--skip-auto-install`, the module only worked when
  another addon in the same database required `mrp_account` explicitly
  (`deltatech_mrp_cost` did). Installed on its own, both tests failed with
  `AttributeError: 'product.product' object has no attribute
  '_compute_bom_price'`.
