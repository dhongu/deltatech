## 20.0.1.9.0 (2026-12-28)

- [IMP] protected extra line (#4880): the new hook `_is_protected_extra_line` on the order line, `False` by default, lets a module mark an extra line as a fixed amount that is not part of the price, for example a packaging deposit. A protected line:
  - takes the price of its product, without price list and without the **Extra Percent** of the main product (the amount a module decides through `_get_extra_price_unit` still applies);
  - is left out by the **Discount** wizard of the order, for the discount on lines and for the global discount;
  - does not count for the free shipping threshold, nor for the shipping rules based on the order amount;
  - has no quantity and delete buttons in the eCommerce cart, is not counted as an article and is not offered for reorder.
- `delivery` is now declared as a dependency; it was already installed through `website_sale`.
- Without a module that uses the hook, nothing changes: the regular extra lines keep their behavior.

## 20.0.1.8.0 (2026-12-25)

- [FIX] a product added from the product catalog of the order gets its extra line (SALEEXTRA-003, #4883): the catalog does not run the onchange of the form, so the extra line only appeared on the next change made in the form. The extra line now appears, changes its quantity and is removed together with the product, and stays in the same section of the order.
- [FIX] a confirmed order keeps the extra product and the quantity multiplier it was confirmed with (SALEEXTRA-004, #4884): after a change of these settings on the product, any change of the order lines failed, as Odoo refuses to delete a confirmed line, or recomputed the extra quantity with the new multiplier - the delivered and invoiced quantities of the extra line included. The lines added after the confirmation use the current settings; a line confirmed without an extra line does not get one later.
- [FIX] on a confirmed order, changing the product of the main line sets the quantity of the old extra line to 0, instead of trying to delete it.
- [FIX] an extra line generated outside the form on a confirmed order takes the state of the order. It was created as a draft line, so it was neither delivered nor invoiced.
- New technical fields on the order line: `extra_qty_multiplier` and `extra_source_product_id`. The migration fills them in on the existing extra lines from the quantities on the order, which do not change.

## 20.0.1.7.0 (2026-11-28)

- [IMP] a service extra line (deposit, fee, stamp) is delivered and invoiced together with its main line: its delivered quantity follows the delivered quantity of the main line (new method *Main Line*), and its quantity to invoice follows what the main line has invoiced and has still to invoice, whatever the invoicing policy of the extra product. Before, an extra service invoiced on ordered quantities went entirely on the first invoice of a partially delivered order, and a return did not take it back. An extra line with goods keeps its own deliveries. The lines created before the update keep their previous behavior.
- [IMP] the quantity of the extra line is computed in the unit of measure of the main product: 20 boxes of 12 give 240 extra units. A price in percent of the main line is computed per unit of the product as well, so its total does not change.
- New technical field `extra_main_line_id`: the main line of an extra line.

## 20.0.1.6.0 (2026-11-05)

- [IMP] the unit price of the extra line comes from the new hook `_get_extra_price_unit` (by default, the percent of the main line price), which a module can override together with `_get_extra_product`: for example to charge an amount that differs for each main product, as the green stamp of electrical equipment does (`l10n_ro_green_stamp`).

## 20.0.1.5.2 (2026-10-09)

- Apps Store banner (banner.json).

## 20.0.1.5.1 (2026-10-01)

- [FIX] the extra line was never generated in the order form when `deltatech_sale_pallet` was installed: both modules defined the `order_line` onchange as `sale.order.onchange_order_line`, so the last one loaded replaced the other. The onchange is now `_onchange_order_line_extra_product`.
- [FIX] the price computed for the extra line (percent of the main line) is written with `ignore_price_check`: it comes from the product configuration, not from the seller, so `deltatech_sale_margin` no longer refuses the order (or the cart) when it is under the cost of the extra product. A price typed in on the extra line is still checked.

## 20.0.1.5.0 (2026-10-01)

- Migration to Odoo 20.0, including the SALEEXTRA-001 fix from 19.0.1.5.0 (the extra line is replaced when the product of the main line changes, and the pair is tracked through `is_extra_line`).
- No change to the module code: the `_verify_cart_after_update` hook, `technical_price_unit` and the views it extends are unchanged in Odoo 20.
- Cart tests: `WebsiteSaleCommon` no longer provides `empty_cart` and runs as a salesman, so the tests create the empty cart with `_create_so(order_line=[])` and work on it as sudo, like the shop.

## 19.0.1.5.0

- [FIX] changing the product of the main line replaces the extra line: the extra line of the old product used to stay, with only its quantity updated, so the quotation kept charging and delivering an unrelated extra product. When the new product requires another extra product, the old line is removed and the right one is generated with the computed price; when it requires none, the extra line is removed
- [FIX] deleting the main line deletes its extra line even when the product no longer has an extra product configured, so no orphan extra line is left behind; deleting a line whose extra product has an extra product of its own no longer ends in an infinite recursion
- [IMP] the generated line is flagged with the technical field `is_extra_line`, and the pair is found through it instead of through the current configuration of the product. A migration flags the extra lines of the existing orders

## 19.0.1.4.1

- Own module icon, instead of the generic gears it had.

## 19.0.1.4.0

- [IMP] the product of the extra line goes through a hook, `SaleOrderLine._get_extra_product()`, instead of being read from `product_id.extra_product_id` in place. A module can now decide the extra product from the order line, so the line no longer requires the field to be filled in on every product. The default behaviour is unchanged

## 19.0.1.3.1

- [FIX] the field tooltips are now IDENTICAL to the ones in `deltatech_purchase_add_extra_line`: both modules declare the same three fields on `product.template`, so with both installed the last one loaded wins and divergent wording made the tooltip depend on the load order. They are neutral as to the kind of document ("ordered") and mention both the price list and the vendor price

## 19.0.1.3.0

- [IMP] Romanian translation (`i18n/ro.po`): the group **Extra Line** and the fields **Extra Product**, **Extra Percent**, **Extra Qty** are now translated into Romanian, instead of staying in English on a Romanian interface
- [IMP] the field tooltips describe the current behaviour: the percent tooltip no longer claims that a zero percent uses the price of the extra product "directly" (since 19.0.1.1.0 the standard price computation applies, with the pricelist, currency and unit of measure of the order), and the quantity tooltip states that the value is a multiplier of the main line quantity

## 19.0.1.2.0

- [FIX] the e-commerce cart generates the extra line again: the module hooked on `_cart_update`, a method that no longer exists in the `website_sale` of Odoo 19 (replaced by `_cart_add` and `_cart_update_line_quantity`), so the override was dead code and orders placed from the shop got no extra line. The `_verify_cart_after_update` hook, called after both cart methods, is used instead
- [IMP] tests on the cart flow: the extra line is created when the main product is added, its quantity follows a quantity change (including the `Extra Qty` multiplier), a price typed in on it is kept, and it is removed together with the main line

## 19.0.1.1.1

- [FIX] the test on the currency of the extra line no longer assumes the company is not in the currency of the test pricelist: it builds its own currency, so no conversion is silently skipped

## 19.0.1.1.0

- [IMP] a unit price typed in on the extra line is kept: the price computed from the main line (percent or list price) is no longer written back over it. The quantity keeps following the main line. Deleting the extra line is the way back to the computed price — it is regenerated on the next change of the order lines
- [FIX] a manual price is recognized on every flow, not only in the sale order form: the price set by the module is recorded in the technical field `extra_price_computed`, so lines changed through `write()`, an import, XML-RPC or the website checkout are detected as well
- [FIX] a pricelist recomputation (which rewrites `price_unit` and `technical_price_unit` together) is no longer mistaken for a manual price, so the extra line goes back to its computed price
- [FIX] with a zero percent, the price of the extra line no longer comes from `lst_price` (the list price of the product, in the currency of the company): the standard price computation applies instead, so the pricelist, the currency of the order and the unit of measure are taken into account
