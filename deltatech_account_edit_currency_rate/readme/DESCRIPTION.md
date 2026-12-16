Features
========

This module allows users to edit the currency exchange rate directly on invoice documents.
It provides more flexibility when dealing with foreign currency invoices that may have a specific exchange rate different from the standard daily rate.

Key Features
------------

- Manual edit of the currency exchange rate on Customer Invoices and Vendor Bills.
- Automatic recalculation of accounting amounts based on the user-defined rate.
- Support for multi-currency environments in Odoo.
- Ensures consistency between the invoice document and the recorded financial amounts.

Usage
-----

- Open an invoice in draft state.
- Locate the currency and exchange rate fields.
- Edit the exchange rate as needed.
- The amounts in company currency will be updated according to the new rate.

Not intended for Romanian companies
-----------------------------------

Do not use the custom rate on the invoices of companies that keep their books in Romania:

- A foreign currency transaction is recorded in accounting at the exchange rate communicated by the National Bank of Romania (BNR) on the date of the transaction (OMFP 1802/2014, point 319). If the rate on the invoice is wrong, correct the invoice date or the BNR rate in the currency table, not the invoice.
- Art. 290 (2) of the Fiscal Code also allows the ECB rate, or the rate of the settlement bank when the contract provides for it, but only for the VAT taxable base. This module applies one rate to the whole invoice, including the journal entry, so it does not cover that case.
- On imports of goods, the customs rate belongs to the customs import declaration (DVI), not to the supplier invoice, which stays at the BNR rate.

The module does not check the rate entered by the user.
