## 18.0.1.1.3 (2026-12-24)

- **Fix: the below-cost check no longer corrupts the net unit price of the line.** The check runs on every `write` of a line, including the one made by the price computation in the middle of a recomputation. There it read `price_reduce_taxexcl` and stored it as old subtotal / new quantity (221.11 instead of 331.66), which could then block a sale above cost. It happened when a flow wrote the quantity with `ignore_price_check` and the subtotal was read later without it. Prices already stored wrong are not corrected by the update.
- Fix: a seller without access to the cost field (`groups` added on `purchase_price` by another module) can open, change and confirm an order; the check reads the cost as superuser and still applies the rights of the seller.

## 18.0.1.1.2 (2026-10-22)

- Listed on Odoo Apps as *Sale Margin & Profit* (was *Sale Margin*). The technical name `deltatech_sale_margin` does not change.
