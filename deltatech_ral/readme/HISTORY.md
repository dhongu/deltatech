## 19.0.1.0.10 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.9 (2026-12-03)

- Fix: changing the product on a draft manufacturing order now clears the RAL
  pigment deduced for the previous product when the new product has no
  matching color, so the old pigment is no longer used for the generic
  `RAL 0000` component. An explicit `ral_id` given when the order is created is kept, it is no longer
  overwritten by the pigment deduced from the color (#3547).

## 19.0.1.0.8 (2026-11-03)

- Description and banner rewritten from the code: the lot is not created at
  order confirmation; the pigment is written on the lot when Odoo generates
  it for the order. Documented the automatic pigment choice from the color
  attribute and added a Limitations section.

## 19.0.1.0.7 (2026-10-22)

- Listed on Odoo Apps as *RAL Pigments* (was *RAL*). The technical name `deltatech_ral` does not change.

## 19.0.1.0.6 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.5 (2026-09-29)

- Own module icon, instead of the generic gears it had.
