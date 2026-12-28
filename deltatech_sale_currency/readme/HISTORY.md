## 19.0.0.3.0 (2026-12-28)

- An invoice created from orders in another currency shows the untaxed amount, the tax and the total in the
  order currency, at the **Customer Rate**, and the lines have an optional **Price in Order Currency** column.
- The printed invoice can show, below the legal totals, the rate used (`1 EUR = 5.0968 RON`, with its date
  unless the rate was typed by hand) and the totals in the order currency. Each one is an option of the
  company, off by default: *Accounting > Configuration > Settings > Currencies*.

## 19.0.0.2.0 (2026-12-22)

- Posting a customer invoice converts the order prices again when the date of the rate changed since the
  draft (draft created on another day, batch or RPC posting); the old and new rate are written in the
  chatter. A draft shows a warning and a button *Convert again at the current rate*.
- The rate date is the date the tax becomes due: the invoice date, or the delivery date when all the goods
  were delivered on one day before the invoice date (needs `sale_stock`). Goods delivered on different days
  keep the invoice date, with a chatter note.
- Posting is refused when there is no rate for the date or before it, or when the latest rate is older
  than 4 days (system parameter `deltatech_sale_currency.max_rate_age_days`), instead of converting at
  another rate.
- Prices typed by hand on the invoice lines are kept at posting, with a chatter note.
- Final invoice with down payments: the down payment line is reversed with the amount of the down payment
  invoices, not converted again, and a *Base adjustment* line brings the part of the delivery covered by the
  down payment to the down payment rate (HG 1/2016, Title VII, point 35 para. (2)). Down payments in another
  currency than the final invoice are refused. The down payment amount in the order currency uses the
  rate of the down payment invoice, also when typed by hand.
- A draft without invoice date, posted on another day, is dated today and converted at that day's rate.
- Credit notes keep the prices of the invoice they reverse (no conversion at the credit note date).
- Tests for posting on another day, delivery date, missing rate, down payments.

## 19.0.0.1.0 (2026-12-21)

- New **Customer Rate** on customer invoices created from orders in another currency: shows the rate
  used for the order prices (invoice currency for 1 unit of the order currency), filled in with the
  Odoo rate of the invoice date and editable while the invoice is a draft. A typed rate reprices the
  lines from the order; changing the invoice date brings back the Odoo rate and warns when a typed
  rate is replaced. Same behaviour as *Vendor Rate* in `deltatech_purchase_currency`.
- The invoice prices are set from the order at the invoice date rate also when the invoice is created
  by code, not only on screen.

## 19.0.0.0.4 (2026-10-22)

- Listed on Odoo Apps as *Sale Invoice Currency* (was *Sale Currency*). The technical name `deltatech_sale_currency` does not change.

## 19.0.0.0.3 (2026-10-09)

- Fix SALECUR-001: when the invoice date or currency changes, the sale line price is first
  converted from the sale line unit of measure into the invoice line unit of measure, then
  into the invoice currency (e.g. 10 per Unit becomes 120 per Dozen, not 10 per Dozen).

## 19.0.0.0.2 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.0.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
