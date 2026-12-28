## 19.0.2.12.1 (2026-12-28)

- Fix: in the state *Count Finished*, the server refuses every change of what was entered on the lines, not
  only of the counted quantity: deleting a line, changing its product, location, lot, package, owner,
  price or *Is Ok*, and moving a line to or from another inventory. Until now, only the screen blocked them.
  Cancelling the inventory still works (Refs #4030).

## 19.0.2.12.0 (2026-12-28)

- New option *Blind Count* on the inventory document, off by default: until the count is finished, the
  on hand quantity and the difference are hidden from the users who are not inventory administrators,
  the count sheet is printed without them for everybody, and the counted quantities start from zero
  (Refs #4030).
- New button *Finish Count* and new state *Count Finished*, between the count and the validation: the lines
  can no longer be changed and the location lock stays. An inventory administrator can resume the
  count. The step is optional, except for a blind count, which cannot be validated without it and
  cannot be finished while it has lines not marked *Is Ok*.

## 19.0.2.11.0 (2026-12-26)

- New option *Lock Locations* on the inventory document, off by default: while the inventory is *In
  Progress*, the moves in and out of its locations and of their children are refused, for all the
  products, with a message that names the inventory. The moves of the inventory itself pass.
  Validating or cancelling the inventory removes the lock (Refs #4030).
- An inventory that locks its locations receives its `INV` number at the start, not at validation,
  and does not start if another inventory in progress already locks one of its locations.
- The inventories split with *New inventory for Not Ok* keep the lock and do not block each other.
- The inventories already open at the upgrade are not changed: they lock nothing.

## 19.0.2.10.15 (2026-12-22)

- Tests: aligned with the standard move reference, which names the user assigned to the count.

## 19.0.2.10.14 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.2.10.13 (2026-12-11)

- The *Production Lot* and *Package* columns of the inventory reports (*Inventory Diff* and
  *Inventory Position*) are hidden, per location table, when none of its lines has a value.

## 19.0.2.10.12 (2026-12-02)

- *Confirm Inventory* keeps the lot, owner and package of each quant on the generated inventory
  lines, so a product with several lots in the same location is confirmed instead of failing with
  the duplicate-line error (Refs #3673).
- Saving the Rack/Row/Shelf/Case position without the `warehouse` context no longer silently
  loses it: the warehouse is taken from the `location` in the context (also a sublocation), then
  from the current company warehouse, otherwise a clear error is raised (Refs #3581).

## 19.0.2.10.11 (2026-11-18)

- New setting *Kanban stock by warehouse sequence* (*Inventory > Configuration > Settings*,
  *Traceability*): the stock per warehouse on the product Kanban is listed in the order of the
  warehouses, set by dragging them in *Inventory > Configuration > Warehouses*. Without it the
  warehouses stay in alphabetical order of their names, as before.

## 19.0.2.10.10 (2026-11-18)

- The Rack/Row/Shelf/Case position read with a location in the context now comes from the
  warehouse of that location, also for a sublocation (`B02/Stock/1A/1`). Before, only the stock
  location of a warehouse was recognized and every sublocation got the position of the default
  warehouse.

## 19.0.2.10.9 (2026-10-16)

- The product form has again the *Reserved Transfers* smart button: it counts the transfers that
  currently hold a reservation on the product (on the template, all its variants) and opens their
  list. It was added on 18.0 after the module had been migrated and was missing in 19.0. The
  button is shown for products that track inventory (*Track Inventory*) and to inventory users.

## 19.0.2.10.8 (2026-10-16)

- Searching inventory lines by *Difference* now compares with the requested value (`=`, `!=`,
  `in`, `not in`, `<`, `<=`, `>`, `>=`). Before, `= 0` returned every line of the inventory and
  `!= x` always returned the lines with a nonzero difference, whatever the value.
- Creating a product from *Warehouse Products* or from the product fields of an inventory no longer
  sends the removed product type `product`: the new product is storable goods. The *On Hand* button
  of the *Warehouse Products* form is shown again for storable products (it was hidden for all).
- The *Show manual location fields* setting now controls the Rack/Row/Shelf/Case fields on the
  product forms. On upgrade the setting is turned on, so the fields stay visible until it is
  disabled.

## 19.0.2.10.7 (2026-10-12)

- Removed dead code: the `stock.picking` override of `action_view_stock_valuation_layers` (the
  parent method no longer exists in 19.0, stock valuation layers were removed) and the unused
  `stock.request.count` extension (`wizard/stock_request_count.py`, never imported). No functional
  change.

## 19.0.2.10.6 (2026-10-12)

- The *Clear* button on a counted quant now detaches it from its inventory document and line again.
  The override still used the pre-19.0 method name `action_set_inventory_quantity_to_zero`, which no
  longer exists, so it never ran: after *Clear*, a new count was applied into the old document.

## 19.0.2.10.5 (2026-10-12)

- Tests: new coverage tests for the return, adjustment reason and merge wizards, quant/inventory
  links and quantity rights, inventory states and line generation without locations, line onchanges
  and search helpers, detailed warehouse stock and product warehouse location (93 tests, coverage
  82.7% → 94.9%). No functional change.

## 19.0.2.10.4 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.2.10.3 (2026-10-03)

- INVENTORY-003 (security): the inventory documents (`stock.inventory`) and their lines (`stock.inventory.line`) had no company record rule, so a stock user working in company A could search, read, change or delete the inventories, quantities and owners of other companies. New multi-company rules (`security/ir_rule.xml`) restrict both models to the allowed companies (lines without an inventory stay visible).

## 19.0.2.10.2 (2026-10-01)

- Applying a count on a quant moved since it was counted no longer closes the inventory before the
  conflict is resolved. The inventory stays in progress until the *Conflict in Inventory Adjustment*
  wizard is confirmed, and then the same document is finalized (no second document is created) and
  the note reaches the inventory move.

## 19.0.2.10.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.2.10.0 (2026-09-24)

- **The inventory price no longer revalues the existing stock.** Until now, validating an inventory
  wrote the line *Price* into the product cost with a context key that no longer exists in 19.0
  (`disable_auto_svl`). On average cost products, and on standard cost products on lines with no
  theoretical quantity, this created a `product.value`, i.e. it revalued the whole stock of the
  product, in all locations. Now the product cost is not rewritten: only the surplus of the count
  enters at the line price (the value of the inventory move is difference × line price), and the
  average cost is recomputed as a weighted average. On FIFO the new layer enters at the line price;
  missing quantities still leave at the current cost. On standard cost the line price becomes the
  standard cost only on a line with no theoretical quantity, and only if the product has no valued
  stock in the company.
- The `stock.use_inventory_price` parameter now always decides: when it is off, the line price is
  ignored, including on the lines with no theoretical quantity.
- A **negative counted quantity** raises the explanatory message again, instead of a server error
  (`TypeError`).
- **Include Exhausted Products** works again when *Products* is left empty: the product filter used
  the product type `product`, which no longer exists in 19.0.
- The inventory moves, and therefore the accounting entries, carry the **inventory document name** as
  reference, instead of *Product Quantity Updated (user)*.
- **Inventory Diff** report: on a document with several locations, the missing quantities are no
  longer repeated under every location. The quantity difference keeps its decimals (it was rounded to
  an integer) and the numeric columns are right-aligned again (`text-end`).
- The **Merge** wizard proposes the current date, not the date the server was started.
- The chatter message of **Confirm Stock** shows the location again (broken placeholder).
- Romanian translations completed; the group *Can update quantities* is now translated as such.

## 19.0.2.9.0 (2026-09-14)

- **Grupare** is available again in the product replenishment wizard (*product.replenish*).
  The field existed in 18.0 as `group_id` (`procurement.group`), removed during the 19.0 port because
  the `procurement.group` model no longer exists in core — it has now been replaced with the new O19 mechanism,
  `stock.reference` (`reference_ids` on `stock.move`).
- The grouping is filled in **automatically, once per day and per warehouse**: all replenishments launched
  on the same day, from the same warehouse, receive the same reference and thus end up on a single
  `stock.picking`, instead of a separate document per product. The field remains editable, if a
  different manual grouping is wanted.
- The anti-duplication guard is kept, but it is now per product+reference (not per reference, as it was in
  18.0 per group) — otherwise the automatic daily grouping would block the replenishment of the second
  product on the same day.

## 19.0.2.8.0 (2026-09-10)

- **Valuation snapshot on the inventory line.** The line now carries the unit valuation cost
  (*Unit Value*), the value of the on hand and counted quantities, the estimated difference value and
  the value actually posted at validation (*Posted Value*), with the four totals summed on the
  document. Until now the document showed only quantities and an editable price, so the money impact
  of a count could not be seen anywhere — neither before validating it, nor afterwards.
- The inventory move keeps an **Inventory Line** link (`stock.move.inventory_line_id`), which is how
  the posted value is read back per line.
- All the new fields are restricted to `stock.group_stock_manager`, like the standard valuation
  fields on quants, so warehouse operators keep counting without seeing values.
- Lines created before this version keep an empty *Unit Value*, so their values stay at zero: the
  snapshot is taken when the line is generated and is not reconstructed retroactively.

## 19.0.2.7.5 (2026-09-10)

- Applying an inventory adjustment through the standard *Apply* flow no longer crashes: the counting
  date sent by `stock.inventory.adjustment.name` is accepted and now also dates the generated
  inventory document, not only its moves.

## 19.0.2.7.4 (2026-08-22)

- The **delete guard** on inventory adjustments is active again: only adjustments
  in *Draft* or *Cancelled* state can be deleted. An adjustment that is *In
  Progress* or *Validated* has already generated stock moves, and deleting it
  left those moves behind without their source document. The guard existed in
  18.0 but had been commented out during the 19.0 port, so any adjustment could
  be deleted regardless of its state — silently, with no warning.
- The two documented exceptions are preserved: module uninstall
  (`_force_unlink`) and the explicit merge of adjustments, which deletes the
  merged (validated) documents with `merge_inventory=True` in the context after
  moving their lines and stock moves to the resulting adjustment.

## 19.0.2.7.3 (2026-08-15)

- Imp: `stock.inventory.line.partner_id` is now indexed — a foreign key to `res_partner` on a table that grows with every stock count.
  Context: `res_partner` is referenced by ~158 foreign-key columns; on a production database 77 of them had no index, so a single partner deletion triggered sequential scans over 3.180 MB of tables. Deleting 5.350 merged partner records took over 8 minutes without indexes and 190 seconds with them, foreign keys left ENABLED.

## 19.0.2.7.2 (2026-08-05)

- **Inventory Note** is again carried over to the generated stock move, so the
  reason of a quantity update stays visible in the product move history. The
  18.0 code wrote it to `name`, but in 19.0 the standard no longer returns a
  `name` key in `_get_inventory_move_values` — it uses `inventory_name`, which
  feeds `stock.move.reference` for inventory moves. The line had been commented
  out during a 19.0 cleanup, which silently dropped the per-line reason: the
  note could be filled in, but was stored nowhere permanent.
- The note is cleared when the adjustment is applied, so it is not silently
  reused as the reason of a later adjustment on the same quant (the standard
  `action_clear_inventory_quantity` does not reset custom fields).

## 19.0.2.7.1 (2026-08-04)

- The **Inventory Note** column in the inventory adjustment list is now shown by
  default (`optional="show"` instead of `optional="hide"`). Users had to enable
  it manually from the optional-columns menu to record why a quantity was
  changed, so in practice the reason was almost never filled in. The note is
  used as the name of the generated stock move, which makes it the only
  per-line trace of the reason in the product move history.
