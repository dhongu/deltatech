Sale Currency Extension
=======================

This module provides specialized handling for currency conversion between sales orders and their generated invoices. It's particularly useful for businesses that maintain pricelists in one currency (e.g., EUR) but wish to issue invoices in another (e.g., the journal's currency or company's functional currency like RON).

Key Features
============

1.  **Journal-Based Invoice Currency**:
    *   Automatically sets the currency of the generated invoice based on the selected sales journal's currency.
    *   Overrides Odoo's default behavior of using the sales order's currency for the invoice.

2.  **Automatic Price Conversion**:
    *   Converts unit prices from the sales order's currency to the invoice's currency during the invoicing process.
    *   Uses the rate of the date the VAT becomes due: the invoice date, or the delivery date when the completed deliveries of all the goods lines are on one earlier day (with `sale_stock`; the delivered quantity is not compared with the invoiced one). The prices are converted again when the invoice is posted if that date changed, and posting is refused when the rate is missing or too old, unless a rate was typed by hand.
    *   Ensures that financial records in the accounting journal reflect the correct values in the desired currency.

3.  **Customer Rate on the Invoice**:
    *   When the invoice lines come from orders in another currency, the invoice shows a **Customer Rate** row (e.g. `5.3491 RON per 1 EUR`), filled in with the Odoo rate of the invoice date.
    *   Type another rate (e.g. the one agreed with the customer) and the prices are recomputed at once; changing the invoice date brings back the Odoo rate, with a warning when a typed rate is replaced.

4.  **Down Payments**:
    *   The final invoice deducts the down payment at the amount of its invoice, without converting it again, and adds a base adjustment line for the difference between the two rates. Post the down payment invoice first: a draft one is deducted too, but without the adjustment line.

5.  **Totals in the Order Currency**:
    *   The invoice shows the untaxed amount, the tax and the total in the order currency, and an optional **Price in Order Currency** column on the lines.
    *   Two company options, off by default (*Accounting > Configuration > Settings > Currencies*), print the exchange rate and the totals in the order currency below the legal totals of the invoice.

6.  **Cross-Module Integration**:
    *   Seamlessly integrates with both the **Sales** and **Accounting** modules to ensure a consistent data flow.

Usage
=====

1.  Create a **Sales Order** using a pricelist in a specific currency (e.g., USD).
2.  Ensure a **Sales Journal** with a different currency (e.g., EUR) is selected in the **Journal** field of the sales order (Other Info tab, developer mode). When the field is empty, the invoice is in the company currency.
3.  Confirm the sales order and click **Create Invoice**.
4.  The system will automatically convert the product prices from USD to EUR based on the current exchange rate and set the invoice's currency to EUR.
