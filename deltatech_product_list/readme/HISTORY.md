## 20.0.1.0.5 (2026-12-03)

- Fix: the product domain is now validated on save. A domain that `safe_eval` cannot read
  (for example JSON `true` instead of `True`) is refused instead of silently making the
  list, or a feed built on it, use all products (#4088).

## 20.0.1.0.4 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.1.0.3 (2026-10-22)

- Listed on Odoo Apps as *Product Lists* (was *Product List*). The technical name `deltatech_product_list` does not change.

## 20.0.1.0.2 (2026-10-01)

- Migration to Odoo 20.0: access rights moved to `security/ir.access.csv` (the multi-company rule is kept as a global restriction).

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
