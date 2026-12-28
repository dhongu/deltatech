Prints the product codes under the lines of customer invoices, credit notes and vendor bills, in small grey text:

- the internal reference, unless the description of the line already contains it, as Odoo does by default;
- the barcode;
- the HS code;
- the country of origin, in the language of the customer.

The codes appear in the invoice PDF and on the invoice opened from the customer portal. A code that is missing
on the product is not printed. Each of the four codes can be switched off in the Accounting settings, per company.

The HS code and the country of origin are read from the fields of the *Delivery - Stock* module
(`stock_delivery`) or, if they are empty there, from Intrastat (`account_intrastat`, Enterprise). Without these
modules, only the reference and the barcode are printed.

**Odoo Online**: the module contains no Python code. Besides Odoo.sh and on-premise installations, it can be
used on Odoo Online (Custom plan): download the zip and load it from *Apps > Import Module*.
