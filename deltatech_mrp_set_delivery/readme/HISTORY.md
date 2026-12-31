## 20.0.1.0.3 (2026-12-26)

- Forward-port of 19.0: when only some lines of the delivery were marked as picked, the check read
  all the lines, so a kit could leave incomplete; it now checks only the picked lines (all lines when
  none is picked).
- The same kit on two lines of the order was refused with "quantities do not match"; the check now
  runs per sales order line.
- Customer returns are no longer checked, so a partial return of a kit is allowed.

## 19.0.1.0.2 (2026-12-04)

- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.1 (2026-10-22)

- Listed on Odoo Apps as *Block Incomplete Kit Deliveries* (was *Deltatech restrict incomplete set deliveries*), with the same title on the Apps banner.
  The technical name `deltatech_mrp_set_delivery` does not change.

## 19.0.1.0.0 (2026-10-17)

- Migration to 19.0.
- The module depends on `sale_mrp`: the check reads the sale order line of the
  delivery moves, which did not exist with `mrp` alone, so validating a kit
  transfer without the Sales app installed raised an error.
- A transfer missing the first component of a restricted set showed a
  technical error instead of the "missing product" message.
- Component quantities are compared with the rounding of the unit of measure,
  so a set split with decimals is no longer refused for a rounding difference.
