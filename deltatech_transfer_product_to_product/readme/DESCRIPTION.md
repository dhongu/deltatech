Moves a quantity of stock from one product to another in the same stock location, in one step:
for example a product recoded (old code → new code), goods regraded or relabelled, or a receipt
booked on the wrong product.

The **Transfer Product to Product** wizard (Inventory ▸ Operations ▸ Adjustments) asks for the
product that leaves the stock, the stock location, the product that replaces it and the quantity,
then creates and validates two internal transfers through the inventory adjustment location:

- the first takes the quantity of the source product out of the stock location;
- the second adds the same quantity of the destination product to that location, for the
  quantity actually taken out.

Before confirming, the wizard warns when the two products have a different cost. When the source
product is only partly available, the standard backorder confirmation applies to both transfers.
