The *BoM Overview* chooses a vendor for the needed quantity, but calculates the components at their current cost. This module shows what a batch costs at the vendor prices for its quantity, for an estimate or a quotation.

- **Vendor prices**: each component is priced from its vendor list, at the price break reached by the total quantity needed for the batch, with the discount, the vendor unit and the exchange rate of the chosen date.
- **Whole batch**: subassemblies, operations, subcontracting services and by-product shares are included. Each line shows its share of the cost.
- **Subassemblies**: priced from their own bill of materials, at the vendor price if there is one, or always as purchased.
- **Last purchase**: for a product without a vendor list, the price of its last confirmed purchase is used, as on the purchase orders.
- **Missing prices**: components without a vendor price are calculated at their current cost and listed in a warning. Quantities below the vendor minimum use the first price break and are listed too.
- **Compare quantities**: up to 12 batch quantities side by side, with the batch cost, the unit cost and the components whose vendor price changes.
- **Cost price**: the unit cost can be set as the cost price of the product, after a confirmation.

Nothing is saved until the cost price is set. With `deltatech_mrp_cost`, the overhead, utilities and salaries can be included too.
