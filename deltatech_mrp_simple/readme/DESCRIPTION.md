Records a simple production without a bill of materials: you list the
components consumed and the products obtained, and the module moves the stock
and values the products obtained at the cost of the components.

**Simple production document.** In **Inventory > Operations > Simple
Production**, a document lists the products to consume (*Consume*) and the
products obtained (*Receipt*), with their quantities and units. **Add lines**
adds several components at once, with the same quantity.

**Two transfers.** **Confirm** creates a consumption transfer and a receipt
transfer, with the operation types chosen on the document (*Picking type
consume* and *Picking type receipt*). Each is validated automatically when its
option (*Validation consume*, *Validation receipt*) is ticked, otherwise it stays
to be validated by hand. Both transfers open from the **Consume** and **Receipt**
smart buttons. A document can be confirmed only once.

**Cost of the products obtained.** The cost of the consumed components (their
cost price times quantity) is split over the products obtained, in proportion
to their standard value (cost price times quantity), or to their quantity when
none has a cost price. **Recompute prices** redoes the split; the *Unit Price*
of a product obtained can also be changed by hand. The receipt enters the stock
valuation at this price, not at the current cost of the product. This applies to
products with the *Average Cost (AVCO)* or *First In First Out (FIFO)* costing
method: with *Standard Price*, the stock stays valued at the standard cost, while the
valuation entry of the receipt uses the price of the document.

**Zero cost check.** A product obtained with a unit price of 0 blocks the
confirmation, unless the system parameter `deltatech_mrp_simple.allow_zero_cost`
is set to `1` (**Settings > Technical > Parameters > System Parameters**, developer mode).

**Product and sale order for the result.** Users in the group *Sale simple
production* see the option *Create product & sale*. When it is ticked,
**Confirm** also:

- creates the final product (storable, unpublished) from *Final product name*,
  *Category for final product* and *Unit of Measure*, or updates the selected
  *Final Product* (its cost and sales price are replaced, and its existing stock is
  revalued). Its cost is the cost of the components and its sales price
  the sum of their sales prices, both per unit of the final quantity;
- adds it as a product obtained;
- creates a quotation for the *Client*, with the client's payment terms and
  pricelist.

**Link with the sale order.** When a *Sale Order* is set on the document, or
created by it, the order shows the **MRP Simple** smart button, which opens the
simple production.

On installation, the administrator is the only member of the group *Sale simple
production*; add other users in **Settings > Users & Companies > Groups**
(developer mode).

## Limitations

- **Add lines** stays available after confirmation, although the lines of a
  confirmed document no longer change the transfers.
- When the quantity of a consumed line changes, its unit goes back to the unit of
  the product. Set the quantity first, then the unit.
- The receipt keeps the full cost of the document when the consumption is done only
  in part (with or without a backorder).
- With **Create product & sale**, leave the *Receipt* list empty: the final product
  is added at the full cost of the components, whatever lines are already there.
- The transfers take the date of the confirmation, not the *Date* of the document.
