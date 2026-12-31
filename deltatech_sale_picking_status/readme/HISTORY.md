## 20.0.2.0.4 (2026-12-16)

- Fix the delivery status shown twice in the quotation list: Odoo 20 now has its own column there, so the module shows the standard one by default instead of adding another.
- The new *Cancelled* delivery status (all the deliveries of the order are cancelled) is shown in red in the quotation list, like in the standard order list.
- Usage instructions, screenshots and an animated demo added.
- Requires an Odoo 20 build from 15 December 2026 or later.

## 20.0.2.0.3 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.2.0.2 (2026-10-22)

- Listed on Odoo Apps as *Sale Delivery Status* (was *Sale order picking status*). The technical name `deltatech_sale_picking_status` does not change.

## 20.0.2.0.1 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 20.0.2.0.0 (2026-10-03)

- The module becomes an extension of the standard `delivery_status`: the own
  `picking_status` field and the overrides on `stock.picking` are removed.
- Filters by delivery status, list column shown by default, tracking in the
  chatter.
- Migration: saved filters (`ir.filters`) and export templates on
  `picking_status` are rewritten on `delivery_status`; views edited in the
  database that still use the old field are reported in the log.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
