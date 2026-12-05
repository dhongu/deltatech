## 18.0.1.0.2 (2026-12-05)

- Fixed SALETRANSFER-003: no transfer was ever created on 18.0. The lines were filtered on
  `type == "product"`, a value that no longer exists (goods are `consu` with `is_storable`), and
  the automatic validation read `quantity_done`, a field removed from the core. The logic of 19.0
  is ported: storable products, the shortage taken from the forecast of the sale warehouse (stock
  reserved for other orders does not count, planned receipts do), the source warehouse gives only
  its free stock, quantities computed in the product unit, automatic validation with `quantity` and
  `picked` (#4549).
- *Auto Confirm Transfer* is shown on the warehouse form.
- First tests of the module.
