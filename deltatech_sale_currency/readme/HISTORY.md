## 20.0.0.2.0 (2026-12-28)

- An invoice created from orders in another currency shows the untaxed amount, the tax and the total in the
  order currency, at the **Customer Rate**, and the lines have an optional **Price in Order Currency** column.
- The printed invoice can show, below the legal totals, the rate used (`1 EUR = 5.0968 RON`, with its date
  unless the rate was typed by hand) and the totals in the order currency. Each one is an option of the
  company, off by default: *Accounting > Configuration > Settings > Currencies*.

## 20.0.0.1.0 (2026-12-25)

- Port from 19.0 (19.0.0.1.0 and 19.0.0.2.0). **Customer Rate** on the customer invoices created from orders in
  another currency: filled in with the Odoo rate, editable while the invoice is a draft; a typed rate reprices the
  lines from the order.
- Posting converts the order prices again when the date of the rate changed since the draft; the old and new rate are
  written in the chatter. A draft shows a warning and a button *Convert again at the current rate*.
- The rate date is the date the tax becomes due: the invoice date, or the delivery date when all the goods were
  delivered on one day before the invoice date (needs `sale_stock`).
- Posting is refused when no rate applies at that date, or when the latest one is too old (system parameter
  `deltatech_sale_currency.max_rate_age_days`, 4 days by default, 0 to disable). In Odoo 20 a rate applies from the day
  after its date, so the age counts from that day.
- Final invoice with down payments: the down payment is reversed with the amount of the down payment invoices, not
  converted again, and a *Base adjustment* line brings the part covered by the down payment to its rate (HG 1/2016,
  Title VII, point 35 para. (2)), so the down payment account ends at zero. Down payments in another currency than the
  final invoice are refused. A down payment invoice still in draft is deducted with its current amount.
- When only a part of the down payment is deducted on an invoice, only that part is adjusted.
- Drafts made before this version get their prices and down payment line computed again at posting.
- Prices typed by hand are kept at posting; credit notes keep the prices of the invoice they reverse.

## 20.0.0.0.3 (2026-10-22)

- Listed on Odoo Apps as *Sale Invoice Currency* (was *Sale Currency*), with the same title on the Apps banner.
  The technical name `deltatech_sale_currency` does not change.

## 20.0.0.0.2 (2026-10-10)

- Fix SALECUR-001: when the invoice date or currency changes, the sale line price is first
  converted from the sale line unit of measure into the invoice line unit of measure, then
  into the invoice currency (e.g. 10 per Unit becomes 120 per Dozen, not 10 per Dozen).

## 19.0.0.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
