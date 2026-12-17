## 20.0.1.0.0 (2026-12-04)

- Migration to Odoo 20: binary fields hold bytes (`file.content`, `BinaryBytes`) and the
  attachments are written through `raw`.

## 19.0.1.0.0 (2026-12-01)

- New module: import journal entries, invoices (customer, vendor, credit
  notes, optional payment) and opening balances from XLSX, XLS, ODS and
  CSV files, with column mapping, dry run, error report by row and column,
  VAT lines with tax grids, lock dates and downloadable templates.
