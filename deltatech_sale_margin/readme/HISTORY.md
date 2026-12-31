# Changelog

## 20.0.1.4.2 (2026-12-26)

- **Fix: the note left on the order at a confirmation below cost showed its HTML tags** (`<p><b>...`) instead of the formatted text and the list of lines. Product names stay escaped.

## 20.0.1.4.1 (2026-12-26)

- **Fix: on the policy *Block the sale*, a new order below cost could be confirmed by a user without the right to sell below cost** (dhongu/deltatech#4925). Only the change of an existing line was refused. The new order is still saved as a quotation, but its confirmation is refused; a line below cost added to a confirmed order is refused when it is saved. A free line of a product that has a cost counts as below cost.
- Not affected: prices entered or accepted by a user with the right, website and marketplace orders (also when a salesperson confirms them), orders confirmed by the customer (signature or online payment) or settled in the Point of Sale, and the quotations created before this update. A cost that went up after the quotation does not stop the confirmation, as before. Port of 19.0.1.4.1.

## 20.0.1.4.0 (2026-12-25)

- New setting per company, off by default: **Today's cost on undelivered lines**. The cost of the lines not entirely delivered or invoiced is updated when the order is confirmed, with the **Update Cost** button and by a scheduled action (installed inactive, with age limits for quotations and orders). A cost typed by hand is kept until the delivery.
- With the setting on and the policy *Block the sale*, the price is checked against the cost of today when the order is confirmed.

## 20.0.1.3.7 (2026-12-25)

- The below-cost check skips a line whose amounts are being recomputed. If a module writes the discount or the cost of the line from the price computation, the check read `price_reduce_taxexcl` too early and stored it as old subtotal / new quantity, which could then block a sale above cost. The standard flow of 20.0 was not affected, because only a change of price, discount, product, unit, taxes or cost starts the check.
- Fix: a seller without access to the cost field (`groups` added on `purchase_price` by another module) can open, change and confirm an order; the check reads the cost as superuser and still applies the rights of the seller.
- Documentation: *Block the sale* does not check the cost again on confirmation, and the cost group hides the cost on the screen only.

## 20.0.1.3.6 (2026-12-25)

- The daily cost refresh and *Update Purchase Price* with *Price from delivery* no longer overwrite the cost of an invoice line that has no delivery with the current product cost: a cost corrected by hand is kept (dhongu/deltatech#3743).
- *Update Purchase Price* without *Price from delivery* no longer writes the product cost on credit notes: they take the credit note rule (reversal: cost of the invoice line, price reduction: 0) (dhongu/deltatech#3742).

## 20.0.1.3.5 (2026-11-19)

- Port of the 19.0 series 1.3.0-1.3.4 (below): cost price on the customer invoices and the profit report moved here from `deltatech_sale_commission`, no-change-price enforced on the server, below-cost check only when the price changes, profit report fixes. Adapted to Odoo 20 (`ir.access`, `uom_id` on stock moves, `get_str`, `_read_group_select`).

## 20.0.1.3.4 (2026-10-28)

- Profit report: the purchase price is shown per product unit, like the quantity (it was per unit of the invoice line, so a line sold by the dozen showed the cost of a dozen next to a quantity in units). Changing it in the report converts it back to the unit of the line.
- Profit report: a line without a unit of measure keeps its quantity instead of an empty one.
- *Update Purchase Price* without *Price from delivery* converts the product cost to the unit of the invoice line.
- Profit report: new *Storable Products* filter (*Track Inventory* on the product), on by default.

## 20.0.1.3.3 (2026-10-22)

- The *selling below cost* check on customer invoices runs only when the sale price is set or changed, not when the cost is recomputed. Installing the module on a database with draft invoices below cost (the check mode defaults to *Block the sale*) stopped with "You can not sell below the purchase price."; it now installs, and a new line or a changed price below cost is still blocked.

## 20.0.1.3.2 (2026-10-22)

- Listed on Odoo Apps as *Sale Margin & Profit* (was *Sale Margin*). The technical name `deltatech_sale_margin` does not change.

## 20.0.1.3.1 (2026-10-22)

- Consultant sheet: points to *Sale Margin Report by Manufacturer* for the profit per
  manufacturer. Screenshots unchanged.

## 20.0.1.3.0 (2026-10-22)

- **Cost price on the customer invoices and the profit report (*Raport analiză profit*), moved
  here from `deltatech_sale_commission`**, which keeps only the commissions. A database with both
  modules keeps its records, ids and figures. A database with only this module gets the report
  (menu for *Show purchase price* and the sales managers) and the cost on the invoice lines; the
  cost of the old invoices is not computed at the update, run *Update Purchase Price* on them.
- The report accepts other sources of sales (`_extra_sources()`), added with UNION ALL and matched
  by column name with the invoices, so the extensions that add a column keep working. Their rows
  are read-only. Used by `deltatech_sale_margin_pos` for the POS orders without an invoice.
- *Update Purchase Price* and changing the cost in the report are allowed to whoever may change the
  report: the sales managers, and the commission managers with `deltatech_sale_commission`.
- Own module icon (`icon.svg` + `icon.png`), replacing the generic Deltatech one.
- Profit report action: no default grouping by salesperson in the context (it could not be removed from the search bar); it opens grouped by product.
- Margin report list: the product and the invoice are shown, so the lines can be told apart; the cost group gets its Romanian name.
- Consultant sheet, usage guide and screenshots: steps for the cost on the invoice, the profit report and the cost recalculation.

## 19.0.1.2.3 (2026-10-17)

- **Fix (MARGIN-002): the "No change price on sale order" group is enforced on
  the server.** It only made the price and the discount readonly in the order
  form, so the same user could still change them through RPC, another client or
  the discount wizard. Changing `price_unit` or `discount` on an existing line,
  directly or through the order lines, now raises an access error for members
  of the group, unless the new value is the one the pricelist computes.
  Automatic repricing ("Update prices", price recomputed on a product or
  quantity change), marketplace imports, the website cart and delivery, down
  payment and reward lines are still allowed. Creating a line with its own price
  (RMA, EDI and Excel imports) is not restricted.

## 19.0.1.2.2 (2026-10-10)

- Usage guide (`USAGE.md`) rebuilt from the consultant sheet, with numbered steps and screenshots; new `CONFIGURE.md`.

## 19.0.1.2.1 (2026-10-01)

## 20.0.1.2.4 (2026-11-12)

- The *Cost*, *Margin* and *Margin (%)* columns of the sale order lines are shown only to users in the *Show purchase price on sale order lines and customer invoice* group, like the margin total on the order. Before, any internal user could add them from the optional columns menu.

## 20.0.1.2.3 (2026-10-22)

- Listed on Odoo Apps as *Sale Margin & Profit* (was *Sale Margin*), with the same title on the Apps banner.
  The technical name `deltatech_sale_margin` does not change.

## 20.0.1.2.2 (2026-10-01)

- **Fix: delivering and invoicing a confirmed order is no longer blocked.**
  `write()` re-ran the below-cost check on every write on a line, including the
  bookkeeping of a price already accepted (`qty_delivered`, `qty_invoiced`,
  `invoice_lines`, the quantity of a generated line), so in `block` mode a
  partial delivery or an invoice could be refused because of the price. The
  check now runs only when a field that can bring the line below cost is
  written (`_margin_check_fields()`: product, unit, price, discount, taxes,
  cost).

## 20.0.1.2.1 (2026-10-01)

- **Fix (MARGIN-001): the block now follows the same unit policy as the flag.**
  When the line unit and the product's base unit belong to different families
  (e.g. a product with `uom_id` = Units sold per kg), the native conversion
  inflates `purchase_price` (3.00 per Unit becomes 3000.00 per kg). The flag
  already stayed silent on such lines, but `check_sale_price()` (on `write` and
  on confirmation) and the onchange modal still compared the inflated cost, so
  in `block` mode a line with no "below cost" flag could not be saved. Both now
  skip the cost and margin comparison when `_margin_uom_comparable()` is False.
  Same-family units (Box 12 kg against kg) are still compared on the converted
  cost and still blocked. The "no price" check is unchanged.

## 19.0.1.2.0 (2026-08-20)

- **New: the reaction to a below-cost sale is configurable per company** —
  `res.company.sale_margin_check_mode`, in Settings > Sales > Pricing:

  - `block` (default, unchanged behaviour): the price cannot be saved and the
    order cannot be confirmed, unless the user belongs to the bypass groups;
  - `warn`: nothing is ever blocked. The line is flagged, the order shows a
    banner saying it can still be confirmed, and confirming it leaves a single
    note in the chatter;
  - `off`: no flag, no banner, no block.

  `warn` exists for businesses where selling below cost is a routine part of the
  trade — perishable goods, stock clearance, commercial gestures. Blocking there
  stops the daily work, while the actual need is to make it visible and let the
  seller decide. Existing databases keep the historical behaviour: the default is
  `block` and no migration changes it.

- **New: `sale.order.line.margin_below_limit`** — the line is flagged (orange row
  in the order lines) as soon as the seller leaves the price field, which is where
  the decision is made. The flag is readable by anyone: it says THAT the margin is
  under the limit, not what the cost is, so it does not leak the cost to sellers
  who are not allowed to see it. The figure stays on the native, group-restricted
  `margin_percent`.

- **New: unit guard on the comparison.** `purchase_price` is brought into the line
  unit by `sale_margin` / `sale_stock_margin` through
  `product_id.uom_id._compute_price(...)`. Odoo 19 removed the unit category, so
  that multiplies by the absolute factors without checking the family — the root
  of the kilogram hierarchy is the gram, so a cost of 3.00 per Unit becomes
  3000.00 per kg (measured, not assumed). A product whose `uom_id` is wrong would
  therefore report EVERY line as below cost and the warning would be dismissed as
  noise from day one. The comparison now stays silent when the line unit and the
  product's base unit belong to different families. New helper
  `uom.uom._dt_root_uom()`.

- **New: the margin settings are reachable from the interface.**
  `sale.margin_limit` and `sale.margin_limit_check_validate` existed but were only
  reachable through System Parameters, so in practice nobody configured them. They
  are now exposed in Settings > Sales, next to the reaction mode. `sale.margin_limit`
  doubles as the warning threshold: 0 reports only negative margins, a negative
  value tolerates a loss of up to that percentage, a positive value also reports
  thin but positive margins.

- The onchange modal ("Do not sell below the purchase price") now only appears in
  `block` mode. Where selling below cost is routine, a modal on every line ends up
  being dismissed reflexively without being read; the flagged row carries the same
  signal without interrupting.

- In `warn` mode `check_sale_price` stays silent on purpose. It runs on every
  `write` of a line, so the native `message_post` branch produced one chatter entry
  per keystroke on the price. The decision is now logged exactly once, on
  confirmation.

- `sale_stock_margin` is now a declared dependency. It was already pulled in by
  `auto_install`, but the cost used by the check comes from it (the real valuation
  of the delivery), so the behaviour should not depend on install order.

- **19 tests.** They run as an operator who is OUTSIDE the bypass groups, with a
  dedicated test asserting that: running them as root or admin proves nothing,
  since both belong to `group_sale_below_purchase_price` and the native check would
  not have blocked them either. Each mechanism was validated by sabotage — forcing
  the mode back to `block` breaks 4 tests, removing the chatter note or the banner
  wording breaks 2 more, disabling the unit guard breaks 1.

- Two pre-existing behaviours are now pinned down by tests, because they are easy
  to misread: in `block` mode the block fires from `sale.order.line.write`, so an
  order created through the API with inline lines and confirmed without touching a
  line is NOT blocked; blocking on confirmation requires
  `sale.margin_limit_check_validate`.
