## 19.0.1.0.9 (2026-12-14)

- Fix: the *List Price* column shows the variant sales price, including the attribute extra price, the same base the reseller price is computed from (RESELLER-006).

## 19.0.1.0.8 (2026-12-14)

- Fix: the reseller price is the price for one unit; it no longer applies the pricelist volume rules (*Min. Quantity*) for the whole free stock (RESELLER-004).
- Fix: the *Description* column shows the internal product description as plain text, without HTML tags (RESELLER-003).
- Fix: on grouped rows the *List Price* and *Reseller price* columns are no longer summed (RESELLER-005).

## 19.0.1.0.7 (2026-10-22)

- Listed on Odoo Apps as *Stock Report for Resellers* (was *Stock Report Reseller*). The technical name `deltatech_stock_reseller` does not change.

## 19.0.1.0.6 (2026-10-17)

- Fix: a report generated without a reseller pricelist shows the reseller price in the company currency, instead of leaving it without currency (RESELLER-002).

## 19.0.1.0.5 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.4 (2026-10-01)

- Fix: a cached report is reused only when it was generated with the same partner, reseller pricelist and threshold settings (RESELLER-001).

## 19.0.1.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
