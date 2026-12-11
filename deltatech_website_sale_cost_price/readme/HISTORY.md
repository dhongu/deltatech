## 19.0.1.0.5 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.4 (2026-12-02)

- Fix: the cost adjustment no longer depends on the `price_include` flag of the taxes; *Cost Price Includes Tax* now
  explicitly means "the stored cost is a gross amount" (taxes added to / removed from the cost accordingly).
- Fix: the shop list and add-to-cart now compare the price on the same basis as the product page
  (taxes included or excluded, following the website setting).
- Fix: for templates with several variants, the list button is hidden only when the price is below the cost of every
  variant (the template cost is 0).

## 19.0.1.0.3 (2026-10-22)

- Listed on Odoo Apps as *Website Cost Price Protection* (was *Website Sale Cost Price*), with the same title on the Apps banner.
  The technical name `deltatech_website_sale_cost_price` does not change.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
