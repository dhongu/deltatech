## 20.0.1.2.3 (2026-12-08)

- Redrawn module icon: new side-view car (hood, trunk, two windows, headlight, wheels with rims); colour and accent unchanged.

## 20.0.1.2.2 (2026-12-04)

- Migration to Odoo 20: settings read with `get_str`, `_rec_names_search` as tuples, Material
  Symbols icons on the smart buttons.

## 19.0.1.2.2 (2026-11-29)

- Moved from `terrabit-solutions/bitshop` to `dhongu/deltatech`, with its git history, so that
  public suites can depend on it without access to a private repository. No functional change.

## 19.0.1.2.1 (2026-11-26)

- Consultant sheet: screenshot of the Romanian term setting (step 6).

## 19.0.1.2.0

- Romanian term configurable in the sales settings: *utilaj* (default) or *vehicul* for a car
  parts shop. The *vehicul* variant (`i18n_extra/ro_vehicul.po`) is applied to all the vehicle
  modules that ship it, and again after each module update, because Odoo keeps the existing
  translations on update.

## 19.0.1.1.1

- The Vehicles button now works on the product variant form too. The variant form is built on the
  product form and inherited the button, but the variant had no such action: a module extending
  the variant form (for example `deltatech_nap`) failed to install or update with
  *action_view_vehicle_fitments is not a valid action on product.product*.

## 19.0.1.1.0

- Romanian interface: *utilaj* instead of *vehicul* (Mărci utilaje, Tip utilaj), the word used for agricultural machines.
- *Other Names* on the brands: the other spellings of a brand, used to recognize it in category names and imported texts; the brand search finds them too. Moved here from `deltatech_vehicle_fitment_category`, the values are kept.

## 19.0.1.0.0

- Initial version: vehicle catalog (types, brands, series, models, attributes), product
  fitments at brand, series or model level with years and attribute restrictions,
  universal parts and product search by the vehicle they fit.
- Production years are shown without a thousands separator (2008, not 2.008).
- Consultant sheet with screenshots (RO) and usage screenshots (EN).
- Searching products by *Fits Brand / Series / Model* accepts text typed in the search bar and an empty value (products without fitments).
