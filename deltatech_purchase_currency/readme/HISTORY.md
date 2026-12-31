## 20.0.1.2.1 (2026-12-21)

- The extension point for another rate (for example the BNR rate plus a percentage) is
  `account.move._get_purchase_odoo_rate()`, the rate filled in *Vendor Rate*. Overriding only
  `purchase.order.line._get_invoice_price_unit()` was overwritten by the rate filled in since
  1.2.0; its docstring and the module description now say so. A test covers an extension.

## 20.0.1.2.0 (2026-11-19)

- *Vendor Rate* is no longer 0 when not typed: it shows the Odoo (BNR) rate of the bill date.
- Changing the bill date brings the Odoo rate of the new date back into *Vendor Rate*; when it
  replaces a rate typed by hand, a warning names both rates. Type the vendor rate after the bill
  date.

## 20.0.1.1.0 (2026-11-19)

- New *Vendor Rate* on the vendor bill: the rate stated on the supplier invoice (bill currency
  for 1 unit of the order currency). When set, the order prices are converted at this rate
  instead of the Odoo rate of the bill date; the price matching flag uses the same rate.

## 20.0.1.0.0 (2026-11-19)

- First version: invoicing journal on the purchase order, vendor bill in the journal currency,
  prices converted at the bill date rate.
