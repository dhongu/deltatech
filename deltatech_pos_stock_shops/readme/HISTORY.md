## 20.0.1.0.2 (2026-12-22)

- Security: the stock of the other shops is filled only in the data sent to the POS, from the
  shops of the register. It is no longer computed from warehouse ids in the context, which let
  any internal user read the stock of any warehouse over RPC (#4566).
- Product info popup: the shop of the register is found by id and shown first, also when the
  operation type has no warehouse.
- The current shop is bold in the offline popup; the *Shops* field of the settings takes the
  full width.

## 20.0.1.0.1 (2026-12-06)

- Migrated to Odoo 20.0.
- The shop of a register is its `warehouse_id` (core module `pos_stock`, through
  `deltatech_pos_stock`), the same warehouse whose stock the badge shows.
- Quantities rounded with the unit of measure API of 20.0 (`uom.round` / `uom.is_zero`).
- Offline popup and templates written for Owl 3 (`useProps`, `this.` in templates).

## 19.0.1.0.1 (2026-12-06)

- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.0 (2026-10-16)

- New module: the stock of the other shops in the POS — on the product card, as a filter of the
  product list, in the product info popup (limited to the shops) and offline, from the data
  loaded with the session.
