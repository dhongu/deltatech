## 20.0.1.0.6 (2026-12-04)

- Migration to Odoo 20: the unit of the stock move is `uom_id` (was `product_uom`).

## 19.0.1.0.6 (2026-12-03)

- Fix: the location analytic lines are created in the company of the stock move, not in
  the current company of the user, so a transfer of company B validated while company A is
  the active one no longer produces lines in the wrong company or currency. The amount also uses the product cost (`standard_price`) of the move company. Refs #3589.

## 19.0.1.0.5 (2026-10-23)

- Fix: a stock user without analytic accounting rights can validate a transfer again.
  The location analytic lines are read and created in sudo, as a consequence of the
  validation; before, the validation stopped with an access error on the analytic lines.

## 19.0.1.0.4 (2026-10-17)

- Fix: the amount of the location analytic lines is now computed on the quantity
  converted to the product unit of measure; a transfer done in another unit (e.g.
  dozens) was valued with the unit price per product unit times the quantity in the
  move unit (STOCKANALYTIC-001).

## 19.0.1.0.3 (2026-10-09)

- Fix: writing state="done" again on a completed move no longer duplicates the
  location analytic lines; the pair is created once, on the real transition into
  done, and linked to the move (STOCKANALYTIC-002).

## 19.0.1.0.2 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
