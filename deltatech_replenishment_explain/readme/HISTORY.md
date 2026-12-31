## 20.0.1.1.9 (2026-12-22)

- The diagram legend (Forecast / To order) no longer overlaps the "lead time" label.
- The "Demand beyond the horizon" finding shows the horizon in whole days (14, not 14.0).
- The Auto / Manual trigger badge can be translated.
- With several rules selected, the action asks for a single rule instead of silently
  explaining only the first one.

## 19.0.1.1.8 (2026-12-06)

- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.1.7 (2026-10-25)

- Tests: no longer fail when deltatech_auto_reorder_rule is installed in the same
  database (it already created the reordering rule the tests create).

## 19.0.1.1.6 (2026-10-17)

- The explanation no longer counts transfers that stay inside the reordering rule
  location (for example stock to a shelf) as receipts or demand, and no longer warns
  about a stockout for such transfers after the lead horizon. Receipts are matched on
  their final destination, as in the native forecast (multi-step routes).

## 19.0.1.1.5 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.1.4 (2026-10-04)

- Extend unit tests to cover the replenishment explanation values, the scheduled-move
  breakdown, every risk finding, the explanation wizard and the server action.

## 19.0.1.1.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.1.2 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.

**19.0.1.1.1**

- Fix: the "rounded up to a multiple" explanation only recognized the native
  `replenishment_uom_id`, so a legacy `qty_multiple` (from the optional
  deltatech_stock_orderpoint_multiple module) rounded the quantity without any
  explanation being shown. Both sources are now considered.

**19.0.1.1.0**

- Add a visual summary to the "Why this replenishment?" dialog: an SVG quantity
  bar (forecast vs Min / Max, with the to-order gap) and a lead-horizon timeline
  (today -> lead time -> lead horizon date).

**19.0.1.0.0**

- Initial release.