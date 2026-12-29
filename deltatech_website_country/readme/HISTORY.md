## 19.0.1.0.2 (2026-12-29)

- Fix: when the country of the website's company was preselected in the checkout address form, the
  page was sent without its states and with the default order of the zip and city fields, and the
  browser had to load them afterwards. The page now contains the states and the address layout of the
  preselected country (dhongu/deltatech#3706).
- Added the consultant sheet and the usage guide with screenshots; the description matches what the
  module does.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 18.0.1.0.2 (2026-06-10)

- Fix `TypeError` (500 Internal Server Error) on `/shop/address`: `_prepare_address_form_values()` now uses a tolerant `*args, **kwargs` signature, compatible with newer Odoo 18 builds that pass `use_delivery_as_billing` positionally.
