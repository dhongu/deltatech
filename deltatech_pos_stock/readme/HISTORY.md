## 20.0.1.3.0 (2026-12-28)

- **New option per register: *Refuse payment without stock*** (off by default). The server checks the
  stock in the source location of the register when the payment is opened, before a card terminal is
  charged and when the order is validated. If the stock is not enough, the payment is refused and the
  register lists the products, the quantity on the order and the quantity left. Without a connection
  the sale goes on, with a warning. With the option off, nothing changes
  ([#4034](https://github.com/dhongu/deltatech/issues/4034)).

- **Fix: no empty badge on non-storable products.** With *Show stock* ticked and *Show price*
  unticked, products that do not track inventory showed an empty dark badge on their card;
  the badge is now rendered only when it has a price or a quantity to show
  ([#4364](https://github.com/dhongu/deltatech/issues/4364)).

## 20.0.1.2.5 (2026-11-28)

- Migrated to Odoo 20.0.
- Depends on `pos_stock`, the new core module of the POS stock integration (it holds the
  register's warehouse).
- `free_qty` on `product.template` now comes from core; the module's own field is removed
  (keeping it made core write the quantity and the products failed to load for POS users).
- Badge template written for Owl 3.

## 19.0.1.2.5 (2026-11-28)

- Romanian translation completed (the Quantity shown setting and the out-of-stock warning).
- Description: the on hand / available choice and the out-of-stock warning are listed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.2.4 (2026-10-25)

- Tests: the POS badge tests open the register by the button's class, so they also pass
  when pos_hr is installed (it labels the button "Unlock Register" on an opened session).

## 19.0.1.2.3 (2026-10-22)

- Listed on Odoo Apps as *POS Stock Display* (was *POS Stock*). The technical name `deltatech_pos_stock` does not change.

## 19.0.1.2.2 (2026-10-17)

- **Fix: shared products update the badge in every company.** When a stock change
  touched, in the same batch, a product shared between companies and a product of one
  company, only the registers of that company were notified; the registers of the other
  companies kept showing the old stock of the shared product (POSSTOCK-001). Each open
  register now receives the shared products and the products of its own company.

## 19.0.1.2.1 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.2.0 (2026-10-08)

- New POS setting **Quantity shown**: the badge can display the stock *on hand* (the default,
  unchanged behaviour) or the *available* quantity, which subtracts what is already reserved
  for orders that have not left the warehouse yet. Needed wherever the picking is validated by
  the warehouse rather than at the till — on hand does not move until then, so the cashier
  would otherwise be looking at stock that is already sold.
- `free_qty` is now computed on `product.template` by summing its variants. Core aggregates
  `qty_available` and the forecast onto the template but stops short of the free quantity, and
  the POS card is handed a template.
- `stock.quant` also notifies open sessions when `reserved_quantity` changes, so the available
  badge keeps up. Restricted to the registers actually showing the available quantity:
  reservations move with every sale, and registers left on "on hand" must not be woken up.
- Products with nothing left to sell show the quantity in red, and adding one raises a warning
  in the register. The sale still goes through — a hard block would stop the cashier whenever
  the figure in Odoo is behind.

## 19.0.1.1.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.1.0 (2026-08-19)

- Fixed stale stock badge: `qty_available` is a non-stored computed field, so a sale (which
  writes on `stock.quant`, not on `product.template`) never bumps the template's `write_date`.
  The POS incremental sync filters on `write_date`, so it never re-sent the recalculated
  quantity to sessions already open — the badge could stay frozen at a days-old value.
- `stock.quant` now pushes a live `STOCK_SYNCHRONISATION` bus notification (reusing the same
  `pos.bus.mixin` channel core uses for `notify_synchronisation`) whenever a product's on-hand
  quantity changes, to every open POS session with `display_stock` enabled. The frontend
  subscribes to it and merges the fresh `product.template` data straight into the in-memory
  model, independent of the `write_date`-based sync.

## 19.0.1.0.0 (2026-08-14)

- Migrated to Odoo 19.0.
- Stock loading moved from `product.product` to `product.template`: in 19.0 the POS product card
  receives a template, so `qty_available` has to be loaded on the template.
- Adapted to the 19.0 loading API: `_load_pos_data_fields()` now receives the `pos.config` recordset
  and the removed `_load_pos_data()` hook was replaced by `_load_pos_data_read()`.
- POS JS patch adapted to the 19.0 asset paths (`app/components/product_card`, `app/hooks/pos_hook`)
  and the removed `getProductPriceFormatted()` helper was replaced by `getTaxDetails()` + `formatCurrency()`,
  honouring the `iface_tax_included` setting.
- Card template anchored on `div.product-content`; the `div.product-information-tag` element it used
  to extend no longer exists in 19.0.
- Added a POS frontend test asserting that the badge renders both the price and the on-hand quantity.
