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
