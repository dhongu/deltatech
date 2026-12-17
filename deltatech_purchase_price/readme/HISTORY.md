## 20.0.1.2.17 (2026-12-14)

- **Fix: the vendor price keeps the negotiated discount** (#4104). With "Force price at
  validation", confirming a purchase order or posting a vendor bill wrote only the gross
  price of the line on the vendor price and left its old discount, so a confirmed 100 with
  20% discount came back as 100 without discount on the next quotation. The discount of
  the line is now written together with the price. On receipt ("Update product price"),
  the net price of the line was written as the vendor price while its discount stayed, so
  the discount was applied twice; the vendor price is now the gross price with the line
  discount.

## 20.0.1.2.16 (2026-12-14)

- **Fix: the forced price at validation updates only the vendor price that applies to the line**
  (#4103). With "Force price at validation" on, confirming a purchase order or posting a vendor
  bill rewrote every price of the vendor on the template: the prices of the other variants and
  the quantity tiers. Now only one row is updated: the row of the bought variant (or the
  template row when the variant has none), valid at the document date and for its company, and
  the highest quantity tier reached by the line quantity. Buying 1 unit of variant A no longer
  changes the price of variant B or the price from 100 units.

## 20.0.1.2.15 (2026-12-03)

- **Fix: the receipt no longer overwrites the vendor price with a price in the wrong unit.**
  When "Update product price" is on, the price of the receipt (expressed in the product unit)
  is converted to the unit of the vendor price before it is written, as already done on order
  confirmation and bill posting. A vendor price of 120 per dozen is no longer replaced by 10.
  Refs #3588. Port of 19.0.1.2.17.

## 20.0.1.2.14 (2026-11-20)

- **Fix: the upgrade no longer fails when the template still has a numeric
  `last_purchase_price`** (#3587). The migration to 19.0.1.2.6 assigned the
  numeric template price to the company-dependent (`jsonb`) column of the
  variants, which raised a type error, or a missing-column error when the
  column did not exist yet. The column is now created if missing, the value is
  written under the company key (every company for a shared template), a value
  already migrated is kept, and all active variants of a multi-variant template
  receive the price instead of losing it. Port of 19.0.1.2.16.

## 20.0.1.2.13 (2026-11-12)

- **Change: editing the price on a vendor line (`product.supplierinfo`) no
  longer updates the last purchase price of the product.** The last purchase
  price is now changed only by a manual edit on the product or by a receipt,
  not as a side effect of creating or changing a vendor price.
  Removed the `update_last_purchase_price` method and the
  `from_po_confirmation` context key it needed. Port of 19.0.1.2.15.
- **Fix: the trade markup no longer keeps a value computed with an old
  purchase price.** With *Update list price* disabled, changing the last
  purchase price on the product form did not touch the markup, so a markup
  derived from a mistyped purchase price stayed on the product after the price
  was corrected. The markup is now recomputed from the current sale price
  (without taxes) and the new purchase price; the sale price is left unchanged.
  Port of 19.0.1.2.14.
- **Docs: consultant sheet (`readme/FISA_CONSULTANT.md`), usage guide and
  screenshots**, ported from 19.0 and updated to the new behaviour; the
  screenshots are generated on 20.0 by `tests/test_screenshots.py`.

## 20.0.1.2.12 (2026-10-15)

- **New vendor pricing rows no longer take the product cost as unit price.**
  On the *Purchase* tab of a product (template or variant), a new vendor line
  was pre-filled with the product cost (e.g. 99.01), which was easy to save by
  mistake as the vendor price. The unit price of a new line now starts at 0.
  Port of 19.0.1.2.12.

## 20.0.1.2.11 (2026-10-07)

- **Fix: `product.supplierinfo.create` lipsea decoratorul
  `@api.model_create_multi`.** Semnătura (`vals_list`) aștepta o listă de
  dict-uri, dar fără decorator ORM-ul nu garanta asta — un apel cu un singur
  dict ar fi ajuns direct în `super().create()` cu forma greșită.

## 20.0.1.2.10 (2026-10-04)

- **Fix (PURCHASEPRICE-002): forced supplier-price update converts the price
  to the unit of the supplier pricing row.** With *Force price at validation*
  enabled, confirming a purchase order or posting a vendor bill in a unit
  different from the product unit converted the price to the product unit,
  even when the supplier row is in another unit. The price is now converted
  to the unit of the supplier pricing row (e.g. 240 per dozen on the PO is
  written as 20 on a supplier row in units). Port of 19.0.1.2.10
  (dhongu/deltatech#3111); on 20.0 the purchase line and the supplier row use
  `uom_id` (19.0: `product_uom_id`), the removed-field crash of 19.0 did not
  exist on 20.0.
- **Fix (PURCHASEPRICE-001): the automatic sale price update uses the
  currency of the active company.** With *Update list price* enabled, the
  purchase price of a company was treated as an amount in the currency of the
  user's default company, so in a company with another currency the sale
  price was wrong. The cost is now converted from the currency of the active
  company (the one the company-dependent purchase price is read in), with
  that company's rates. Port of 19.0.1.2.11 (dhongu/deltatech#3117).

## 20.0.1.2.9 (2026-09-29)

- Own module icon, instead of the generic gears it had.
