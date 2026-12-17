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
