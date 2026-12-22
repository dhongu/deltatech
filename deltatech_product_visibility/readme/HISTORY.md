## 19.0.1.0.7 (2026-12-22)

- The criteria menu moved to **Website > eCommerce > Products > Product Visibility**, so it shows without the Sales app.
- The interface is in English, with the Romanian translation in `ro.po`; the default criteria
  get an English name on upgrade, unless they were renamed. *Weight* is translated as *Pondere*.
- **Recompute Visibility Scores** is shown only to Settings administrators and no longer fails
  with an access error.
- The *Internal reference (SKU)* criterion is met on a product with variants when at least one
  active variant has an internal reference; the score of these products is recomputed on upgrade.
- The *Good* level has the same color on the form and in the product list.

## 19.0.1.0.6 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.5 (2026-12-06)

- Description corrected after the code where it differed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.4 (2026-10-17)

- Visibility criteria no longer accept negative weights, so the product score stays between 0 and 100.

## 19.0.1.0.3 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
