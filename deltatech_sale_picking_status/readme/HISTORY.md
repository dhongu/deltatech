## 19.0.1.0.6 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.5 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.4 (2026-10-22)

- Listed on Odoo Apps as *Sale Delivery Status* (was *Sale order picking status*). The technical name `deltatech_sale_picking_status` does not change.

## 19.0.1.0.3 (2026-10-17)

- The picking status now follows every change of the order state: an order cancelled
  and reset to quotation is shown again as "In Progress", and a cancelled quotation as
  "Done", in lists and filters (#3470).
- The module update recomputes the picking status of existing orders, so statuses
  left wrong by the previous version are corrected right away (#3470).

## 19.0.1.0.2 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
