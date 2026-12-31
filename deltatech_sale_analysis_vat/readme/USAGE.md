The module has no settings of its own. It adds the VAT rate to the standard Invoices
Analysis and Point of Sale Orders Analysis reports.

**1. Exempt sales at the register follow the fiscal position**

A sale under a fiscal position that replaces the product's VAT keeps the replacing tax.
In the Romanian chart of accounts, the tax *0% EX G* replaces *21% G* (and the other
product rates) under the *Extra-Community Regime* fiscal position.

![Tax 0% EX G, type Sales, 0%: Fiscal Position Extra-Community Regime and Replaces 19% G, 21% G, 9% G, 11% G, 5% G and 0% G, both highlighted](static/description/en/01_taxa_export_inlocuieste_21.png)

On the Point of Sale order (**Point of Sale → Orders → Orders**), the **Taxes** column
shows the tax actually applied: *0% EX G*, not the product's 21%.

![Paid Point of Sale order of customer Alpen Kaffee GmbH: Fiscal Position Extra-Community Regime highlighted; the Espressor automat line at 1,200.00 lei with tax 0% EX G highlighted; Taxes 0.00 lei](static/description/en/02_bon_pos_regim_extracomunitar.png)

**2. Point of Sale Orders Analysis by VAT rate**

Open **Point of Sale → Reporting → Orders**, switch to the pivot view and group the rows
by **VAT Rate**. Group the columns by **Invoiced**, or use the **Receipts without
Invoice** / **Receipts with Invoice** filters. The receipt sold under the fiscal position
is reported under *VAT Exempt*.

![Orders Analysis pivot: rows VAT 21% and VAT Exempt, columns No and Yes by Invoiced, with Subtotal w/o Tax and Total Price; VAT 21% has 207.00 not invoiced and 138.00 invoiced, VAT Exempt has 1,200.00 not invoiced](static/description/en/03_analiza_pos_pe_cota_tva.png)

**3. Invoices Analysis by VAT rate, without duplicating receipts**

Open **Invoicing → Reporting → Management → Invoice Analysis**, switch to the pivot view
and group the rows by **VAT Rate**. Group the columns by **Fiscal Receipt Invoice**, or use
the **Invoices for Fiscal Receipts** / **Invoices without Fiscal Receipt** filters. An
invoice issued for a fiscal receipt is flagged: its value is already in the receipt.

![Invoices Analysis pivot, filters Invoiced and Customers: row VAT 21%, columns No and Yes by Fiscal Receipt Invoice, with Untaxed Amount and Total; 2,400.00 on the regular invoice, 138.00 on the invoice issued for a receipt](static/description/en/04_analiza_facturi_pe_cota_tva.png)

**Turnover of a period, without duplication:** the whole Orders Analysis (receipts not cancelled),
plus the Invoices Analysis for customer invoices filtered on *Invoices without Fiscal Receipt*.

The screenshots show an open session. When the session is closed, Odoo creates one sales document
for its receipts without an invoice: they move to *Invoiced* = Yes, and the document is flagged as a
fiscal receipt invoice. The turnover above does not change.
