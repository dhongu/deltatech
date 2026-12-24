## 19.0.1.1.1 (2026-12-24)

- The four category prices are computed as superuser again: website visitors, who cannot read the cost, got an access error for a product based on the last purchase price but without one (regression of 19.0.1.1.0).

## 19.0.1.1.0 (2026-12-22)

- The Bronze, Copper, Silver and Gold prices and the price issue flag are computed per company, from the cost, last purchase price and taxes of the current company, instead of one value stored for all companies (PRICE-003). A product shared between companies with different costs now shows the right prices in each of them.
- The four prices and the price issue flag are no longer stored: changes on them are no longer tracked in the chatter (the cost, list price and percentages are still tracked), and the "Price Issue" filter is evaluated on the current company when searching. The old columns are dropped on upgrade.

## 19.0.1.0.4 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.3 (2026-10-01)

- Category prices add the price-included taxes through the Odoo tax engine: fixed and grouped taxes are no longer treated as percentages, and taxes not included in the price are no longer added (PRICE-001).
- Category prices are recomputed when an existing tax changes its amount, type or price inclusion (PRICE-002).

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
