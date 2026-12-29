Writes the total amount in words under the totals of the purchase order, as Odoo already does on customer invoices.

- It appears in the PDF, in the language of the vendor, and on the vendor portal, in the language of the page.
- Odoo writes the name of the currency in the language of the document; for the currencies it cannot
  translate, the name comes from the currency settings.
- It can be switched off in the Purchase settings, per company.

The request for quotation has no totals in Odoo, so it has no amount in words either.

**Odoo Online**: the module contains no Python code. Besides Odoo.sh and on-premise installations, it can be
used on Odoo Online (Custom plan): download the zip and load it from *Apps > Import Module*.
