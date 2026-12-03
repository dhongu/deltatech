## 19.0.1.0.6 (2026-12-03)

- Fix (LOGDOCS-001): on a receipt, the *Documents* button looked for the main attachment of the sale order's invoices
  instead of the purchase order's bills. It now shows the main attachment of the vendor bills.
- Removed the override of the *Original Bills* print (`account.report_original_vendor_bill`): since Odoo 19 the
  report no longer calls it, so it had no effect. Printing original bills is unchanged.

## 19.0.1.0.5 (2026-11-03)

- Description, summary and banner rewritten after the code: the module adds a
  Documents smart button on orders, transfers and invoices; there is no central
  Logistics Documents menu and no tagging.

## 19.0.1.0.4 (2026-09-29)

- Own module icon, instead of the generic gears it had.
