## 20.0.1.0.1 (2026-12-06)

- Migration to Odoo 20.0: access rights and the multi-company rules in `ir.access.csv`, the
  manufacturer in the purchase analysis via `_select_list` / `_groupby_list`, Material Symbols icons.
- Test for the purchase analysis grouped by manufacturer.

## 19.0.1.0.1 (2026-11-05)

- Vendor Cost Comparison opens on the current year, grouped by manufacturer: on the whole history
  the pivot blocked the browser.
- Achieved vs Target opened from a target keeps the target when coming back from a drill-down or
  after a reload.
- Quantity targets show the quarter in quantities, like the cumulated columns; the year is shown without a thousands
  separator.

## 19.0.1.0.0 (2026-10-29)

- First version: purchase targets per manufacturer and eCommerce category, achieved vs target
  with the sales of the same products, vendor cost comparison (helpdesk #9868).
