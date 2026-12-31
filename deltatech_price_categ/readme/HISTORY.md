## 20.0.1.1.0 (2026-12-24)

- The Bronze, Copper, Silver and Gold prices and the price issue flag are computed per company, from the cost, last purchase price and taxes of the current company, instead of one value stored for all companies (PRICE-003, #3417). Port of 19.0.1.1.0.
- The four prices and the price issue flag are no longer stored: changes on them are no longer tracked in the chatter (the cost and the list price are still tracked), and the "Price Issue" filter is evaluated on the current company when searching. The old columns are dropped on upgrade.
- The four prices are computed as superuser, so that website visitors, who cannot read the cost, get them without an access error.
- Consultant guide with screenshots of the Odoo 20 screens.

## 19.0.1.0.3 (2026-10-01)

- Category prices add the price-included taxes through the Odoo tax engine: fixed and grouped taxes are no longer treated as percentages, and taxes not included in the price are no longer added (PRICE-001).
- Category prices are recomputed when an existing tax changes its amount, type or price inclusion (PRICE-002).

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
