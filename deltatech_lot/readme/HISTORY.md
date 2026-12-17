## 20.0.1.0.5 (2026-12-03)

- Fix: the lot name generated at validation uses the lot sequence of the product (custom
  prefix) instead of the generic sequence.
- Fix: no lot number is consumed for a line that already has a lot, or on operation types that
  do not create lots (no more gaps in the numbering).
- Fix: the location field is no longer added a second time to the lot form; the standard
  field, visible to stock managers only, is used, so operators cannot relocate stock from the lot form.
- Removed dead code (`_default_lot_name`, `onchange_location_id`).

## 20.0.1.0.4 (2026-11-04)

- Migration to Odoo 20.0: an untracked product has `tracking` False (no more `'none'`); the
  screenshot test highlights the *Track Inventory* (`store_by`) field of the Odoo 20 product form.

## 19.0.1.0.4 (2026-10-22)

- Listed on Odoo Apps as *Lot Generation & Selection* (was *Generate/Select lot*). The technical name `deltatech_lot` does not change.

## 19.0.1.0.3 (2026-10-17)

- The lot location is refreshed when the quantity of an existing quant changes (for
  example when a location is emptied), not only when quants are added or removed.
- A lot held in a single location on several quants (different owners or packages)
  keeps its location instead of showing none.

## 19.0.1.0.2 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
