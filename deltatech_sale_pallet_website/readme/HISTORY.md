## 19.0.1.0.7 (2026-12-22)

- The cart gets the pallets filled by the summed quantity of the lines that
  share a pallet (60 + 60 units at 100 per pallet give one pallet), through
  the fix in `deltatech_sale_pallet` (#4523). Description, usage and
  consultant sheet updated.

## 19.0.1.0.6 (2026-12-07)

- The pallet price on the product page is computed like the unit price shown
  above it: website pricelist (including quantity rules), fiscal position,
  tax included or excluded according to the website setting, website currency.
  It used to show the raw sales price, without taxes or pricelist (#4524).
  The *Pallet Price* field on the product form does not change.

## 19.0.1.0.5 (2026-12-07)

- The pallet quantity on the product page is formatted like the other numbers
  of the shop (*When buying 100 units*), instead of the raw float (*100.0*).

## 19.0.1.0.4 (2026-11-03)

- Description and banner rewritten from the code: the shop follows the
  *Pallet Product* and *Pallet Qty Min* fields of the product, not the
  *Pallet* flag of the product category; removed the checkout rules that the
  module does not have; documented how the cart counts full pallets.

## 19.0.1.0.3 (2026-10-22)

- Listed on Odoo Apps as *Pallet Sales on Website* (was *Sale Pallet Website*). The technical name `deltatech_sale_pallet_website` does not change.

## 19.0.1.0.2 (2026-10-16)

- The pallet lines of the shop cart are now updated before the delivery price and the cart quantity are recalculated, so both include them.
- Removing the last product that needs a pallet from the cart also removes its pallet line.
- Pallet lines added to the cart are marked as generated pallet lines (`is_pallet_line`), like the ones on the sales order.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
