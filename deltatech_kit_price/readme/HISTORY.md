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
