Adds a VAT dimension to the standard sales analysis reports, so the turnover of a
period can be broken down by VAT rate without leaving the pivot views.

**Invoice Analysis** (`account.invoice.report`) gains:

- **VAT Rate** (tax group) and **VAT** (tax) as filter and group by;
- **Invoice for Fiscal Receipt** — flags invoices issued for an existing Point of Sale
  order, with filters to show or hide them. This is what keeps the turnover from being
  counted twice when the invoice analysis is read next to the Point of Sale analysis:
  the value of such an invoice is already part of the fiscal receipt.

**Point of Sale Analysis** (`report.pos.order`) gains:

- **VAT Rate** and **VAT** as filter and group by;
- **Receipts without Invoice** / **Receipts with Invoice** filters.

On receipts, the VAT is the one actually applied to the sale, after the order's fiscal
position: a receipt sold under a fiscal position that replaces 21% VAT with an exempt
tax is reported under the exempt rate, not under the product's 21%.

Only percentage taxes are treated as VAT. Fixed taxes (green tax, deposit return
scheme) are ignored, so every line keeps at most one VAT rate (none when the line
has no percentage tax, e.g. when the fiscal position removes it) and no line is
duplicated in the reports.

Turnover of a period, without duplication, is the Point of Sale Analysis filtered on
"Receipts without Invoice" plus the whole Invoice Analysis for customer invoices.

**About the "In-App Purchases" label on the Odoo Apps Store.** This module does not use any IAP service and does not consume credits. On Odoo 19 the label comes from the standard Point of Sale module, which depends on `partner_autocomplete` (Odoo's partner autocomplete service).
