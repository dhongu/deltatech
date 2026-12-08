## 19.0.1.0.13 (2026-12-08)

- The History tab shows when the yearly quantities were last computed (by the **Refresh** button or
  by the nightly cron).
- Clean-up: removed code that was no longer used in 19.0 (the old ORM computation of the history,
  the region/supplier grouping of the invoice analysis, a fully commented file) and the
  `last_sale_date` field, which was never filled; a migration script drops its column
  (INVOICEHISTORY-002).

## 19.0.1.0.12 (2026-12-02)

- Fix: the **Invoiced** smart button (described as "View Invoices") was missing from the product
  form, and its action grouped on fields that no longer exist; it now opens the Invoice Analysis
  on the sales of the product, by year and document type.
- Fix: the History tab is read-only and lists the most recent year first.
- Docs: consultant sheet (RO) with screenshots, English usage screenshots and demo GIF.

## 19.0.1.0.11 (2026-10-14)

- Fix: the invoice history subtracts credit notes (customer and vendor) instead of adding them, and
  converts the quantities to the unit of the product (INVOICEHISTORY-001).

## 19.0.1.0.10 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 19.0.1.0.9

- Own module icon, instead of the generic gears it had.

## 19.0.1.0.8

- [MIG] migrated to Odoo 19.0
- [REF] use `odoo.tools.SQL` builder in `_compute_invoice_history_sql` (mandatory in 19.0)
- [REF] port `_compute_invoice_history` from deprecated `read_group` to `_read_group` (tuple-based API, returns `date` for `:year` groupby)

## 18.0.1.0.8

- [FIX] add `refresh_invoice_history` on `product.product` (delegates to template); the button is inherited into `product.product_normal_form_view` and validation failed when only the template defined the method
