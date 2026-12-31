Import **journal entries**, **invoices** and **opening balances** from
Excel (XLSX, XLS, ODS) or CSV files, with column mapping, a dry run
before anything is written and an error report by row and column. Built
for go-lives (balances and open invoices of the previous accounting
program) and for the monthly entries that come as spreadsheets (payroll,
accruals, allocations).

Built on `deltatech_import_lines`: same file readers, same saved column
mappings, same steps (file → columns → preview → import).

## Key Features

- **Import journal entries from Excel**: the rows are grouped into
  entries by number, date and journal. An entry that does not balance is
  refused as a whole, never imported partially.
- **VAT lines with the right tax grids**: a row with a tax is the base
  line, or the VAT line when its account is the VAT account of the tax.
  The module sets the tax, the tax distribution line and the grid tags,
  keeping the amounts of the file (no recomputation, no rounding
  differences), so the amounts appear in the tax report.
- **Import invoices from Excel**: customer invoices, vendor bills and
  credit notes, header and lines on the same rows, one document per
  number. Product by internal reference or barcode, account by code,
  taxes by name or label on invoices, partner by tax ID, reference or
  name.
- **Payments of open invoices**: optional payment amount, date and
  journal per invoice, registered after posting.
- **Opening balance import**: debit and credit balances of the trial
  balance, by account and partner, in one entry; the difference goes to
  a counterpart account you choose (e.g. 891), or the file is refused.
- **Lock dates respected**: rows in a locked period (fiscal year,
  sales/purchases, tax, hard lock) are shown as errors in the preview.
- **Dry run**: the preview lists every row with its document, status,
  column and message; nothing is written until **Import**.
- **Analytic distribution** (`CODE` or `CODE1:60;CODE2:40`), partner,
  currency, amount in currency and due date on journal entry lines;
  analytic distribution on invoice lines.
- **Templates**: a **Download Template** button per type gives an XLSX
  with the expected columns, recognised without manual mapping. Romanian
  column titles (Cont, Sold final debitor, Scadență…) are recognised too.
- **Audit trail**: the source file is attached to every created document.

Works on Odoo Community and Enterprise (the menu is in the Accounting
app, for accountants).
