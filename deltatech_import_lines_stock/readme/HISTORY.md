## 20.0.1.0.1 (2026-12-03)

- Fix: a row with a lot in a unit other than the product unit (e.g. 12 dozen) no longer prepares
  the detailed line with 12 units instead of 144: the quantity is converted to the product unit
  before the native helper is called. Refs #3990.

## 19.0.1.0.0 (2026-10-26)

- New module: **Import Lines** on transfers and **Import Counts** on Physical Inventory, with lots and serial numbers.
