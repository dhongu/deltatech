## 20.0.1.0.5 (2026-12-17)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.
- Docs: screenshots of the flow in the consultant sheet.

## 20.0.1.0.4 (2026-12-04)

- Test: the view arch is read as text even when another installed module (e.g. `l10n_ro_config`) returns it as bytes.

## 20.0.1.0.3 (2026-10-22)

- Listed on Odoo Apps as *Product Category Colors* (was *Products Category Color*). The technical name `deltatech_product_category_color` does not change.

## 20.0.1.0.2 (2026-10-15)

- `stock.picking.categ_ids` is computed from the moves (not cancelled) instead of the move lines: transfers that are not reserved yet have no move lines, so they showed no category. Tests added.

## 20.0.1.0.1 (2026-10-02)

- Migration to 20.0.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
