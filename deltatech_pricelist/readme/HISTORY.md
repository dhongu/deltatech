## 19.0.1.0.6 (2026-12-14)

- Removed the dead views `pricelist_view.xml` and `product_view.xml` (never loaded, listed only under
  `oca_data_manual`, and referencing fields that no longer exist) (#3959).

## 19.0.1.0.5 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.4 (2026-12-03)

- Fix: the price list currency of a company now defaults to the company currency instead of EUR;
  on installation each existing company gets its own currency, so products no longer switch to EUR.
  The product currency falls back to the company currency when no price list currency is set (#3910).
- Description, consultant sheet and tests updated for the new default (including the `post_init_hook`).
- Removed the unused `price_text` model file (it was never imported).

## 19.0.1.0.3 (2026-11-03)

- Description rewritten from the code: the price list currency is set per company (default EUR), not per product.
- Documented that on installation all companies get EUR as price list currency.
- Summary and banner corrected; removed the readable discount formula on price rules, which is not active.

## 19.0.1.0.2 (2026-10-22)

- Listed on Odoo Apps as *Pricelist Currency Extension* (was *Price List Currency Extension*). The technical name `deltatech_pricelist` does not change.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
