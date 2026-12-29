Shelves already have a capacity, but the reordering rules are filled in by hand, product by product, and are forgotten when the shelves are rearranged. This module calculates the minimum and the maximum of the rules from the capacity of the shelves of each product.

- **One action per warehouse**: The *Rules from Capacity* button of the warehouse shows, for each product, the current and the new minimum and maximum and what will happen to its rule. Nothing changes until you apply it.
- **Maximum from capacity**: The maximum is the sum of the capacities of the product's shelves. The capacity comes from the storage category of the shelf, per product, or from *Max products (leaf)* when the shelf holds a single product. If a shelf has both, the smaller one is used.
- **Minimum as a percentage**: The minimum is a percentage of the maximum, kept on the warehouse (25% by default).
- **Out of stock products keep their rule**: An emptied shelf still belongs to its product until another product takes it, so the rule is not lost when the product has to be ordered. If the storage category allows mixed products, a product with its own capacity in the category keeps it even then.
- **Rules without capacity are archived**: Only the rules made by this action are changed or archived. They are restored when the capacity is back.
- **Rules made by hand are kept**: They are listed in the preview, but not changed. The empty rules (minimum and maximum 0) created with each new product by *Auto Reorder Rules* can be taken over; without capacity they go back to 0.

The module connects *Auto Reorder Rules* and *Putaway Strategy* and is installed automatically when both are present. It works on Community.

## Limitations

- The rules are made on the stock location of the warehouse, one for each product, not on each shelf.
- Only locations without sublocations count, in the stock location of the warehouse.
- A putaway rule counts when it sends a product directly to a shelf. Rules by product category, or towards a zone with several shelves, do not tell which shelf belongs to which product.
- The capacities for packages and the maximum weight of the storage categories are not used.
- The rules are not recalculated by themselves: run the action again after you change the capacities or rearrange the shelves.
