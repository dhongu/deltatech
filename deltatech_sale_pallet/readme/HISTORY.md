# 20.0.1.0.14

- Forward-port from 19.0 (#3556): pallets are now added to the quotation also
  when `deltatech_sale_add_extra_line` is installed; removing the last product
  that needs pallets also removes the pallet line added automatically for it
  (on a confirmed order its quantity is set to 0), pallet lines added by hand
  are kept; the product "Pallet Price" is refreshed when the product price, the
  pallet product, its price or the minimum quantity per pallet changes.

# 20.0.1.0.13

- Apps Store banner (banner.json).

# 20.0.1.0.12

- Fix: the `order_line` onchange is now `_onchange_order_line_pallet`. It was
  named `onchange_order_line`, like the one of `deltatech_sale_add_extra_line`,
  so with both modules installed one of them silently replaced the other.

# 20.0.1.0.11

- Fix: pallet count was wrong near multiples of the minimum quantity per
  pallet (e.g. 199.5 units at 100 per pallet rounded down to 2, 100.5 units
  rounded up to 1). Rounding down/up now uses floor/ceiling with a tolerance
  based on the `Product Unit` precision.

# 20.0.1.0.10

- Own module icon, instead of the generic gears it had.

# Changelog

## 19.0.1.0.9 (2026-08-15)

- Fix: added the missing `stock` dependency. The tests call
  `stock.quant._update_available_quantity()`, which passed only because other
  addons installed alongside brought `stock` into the database.
