## 20.0.1.0.6 (2026-12-04)

- Migration to 20.0.

## 19.0.1.0.6 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.5 (2026-10-22)

- Listed on Odoo Apps as *Portal Order Search* (was *eCommerce Portal*). The technical name `deltatech_website_sale_portal` does not change.

## 19.0.1.0.4 (2026-10-16)

- Fix: in the portal quotations and orders lists, the pager links keep the active
  search, so the next pages show the search results instead of all documents.
- Fix: the search box shows the searched text after the search is applied.

## 19.0.1.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.2 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.

## 19.0.1.0.1 (2026-07-30)

- Fix: replaced the deprecated `odoo.osv.expression` import with `odoo.fields.Domain`
  (`expression.AND` → `Domain.AND`). Since 19.0 `odoo.osv` emits a `DeprecationWarning`
  at import time and is scheduled for removal.
