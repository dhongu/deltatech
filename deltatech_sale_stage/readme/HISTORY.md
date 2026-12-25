## 20.0.1.2.12 (2026-12-25)

- Fix: a user without sales rights (e.g. a stock user) can validate a delivery whose operation type sets a phase on the order; it used to stop with an access error on the order phases. Only reading the phase uses elevated rights: the phase server action, the confirmation and the cancellation still run with the current user's rights.

## 20.0.1.2.11 (2026-12-03)

- Fix: the *invoiced* phase check on the order form was inverted; it now blocks selecting an *Invoiced* phase on an order that is not fully invoiced, instead of one that is.
- Fix: the phase server action now runs only on the order being changed (`active_ids` is set explicitly), instead of inheriting the `active_ids` of the caller's context.

## 20.0.1.2.10 (2026-10-27)

- Posting an invoice no longer fails for users without sales rights (e.g. accountants): the
  order phases are read with elevated rights, and invoices without sale orders skip the phase update.

## 20.0.1.2.9 (2026-10-22)

- Listed on Odoo Apps as *Sale Order Phases* (was *Sale Order Stage*). The technical name `deltatech_sale_stage` does not change.

## 20.0.1.2.8 (2026-10-09)

- Apps Store banner (banner.json).

## 20.0.1.2.7 (2026-09-29)

- Own module icon, instead of the generic gears it had.
