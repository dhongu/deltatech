## 19.0.1.2.12 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.2.11 (2026-12-02)

- Fix: the *invoiced* phase check on the order form was inverted; it now blocks selecting an *Invoiced* phase on an order that is not fully invoiced, instead of one that is.
- Fix: the phase server action now runs only on the order being changed (`active_ids` is set explicitly), instead of inheriting the `active_ids` of the caller's context.

## 19.0.1.2.10 (2026-11-13)

- Fix: posting an invoice linked to a sale order no longer raises `AccessError` on `sale.order.phase` for users without sales rights (e.g. accountants); only reading the phases and writing `phase_id` use elevated rights; the phase server action, confirmation and cancellation still run with the current user's rights.

## 19.0.1.2.9 (2026-10-22)

- Listed on Odoo Apps as *Sale Order Phases* (was *Sale Order Stage*). The technical name `deltatech_sale_stage` does not change.

## 19.0.1.2.8 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.2.7 (2026-09-29)

- Own module icon, instead of the generic gears it had.
