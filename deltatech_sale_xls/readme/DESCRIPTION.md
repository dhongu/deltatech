Customers often send their order, or the changes to it, as a spreadsheet. This module lets the
salesperson export the lines of a sales order to Excel and import them back into the same order,
with the standard Odoo export and import tools.

**Order lines button**: the **Order lines** smart button on the sales order opens the list of its
lines (**Sale Order Lines**: order, product, quantity, unit price). From this list the lines are
exported with the standard **Export**, and a file is loaded with **Import records**; the imported
lines go into this order.

**Import into an empty order**: when the order has no lines yet, every row of the file becomes a new
line of the order.

**Import into an order with lines**: when the order already has lines, each row updates the existing
line with the same product (quantity, price and the other imported columns). The product is
recognized by the internal reference between square brackets (`[CODE] Name`, as in the export) or,
failing that, by its exact name. Rows with an **External ID** (`id`) or `.id` column update exactly
that line. When the same product is on several lines, a row gets the only line not taken by another
row, or the **Description** (`name`) column picks the line; a row that still cannot be matched to a
single line stops the import with an error, instead of updating an arbitrary line. Rows with a
product that is not found or is not on the order cannot be loaded and are reported as warnings on
the import screen.

**Price formula hook**: the `use_specific_price_formula` method is called on the imported unit
prices of a new order, so a customer-specific module can apply its own price rule.

## Limitations

- When the order already has lines, a row for a new product cannot add a line: it is skipped and
  reported as a warning.
- A file with more rows for a product than the order has lines with it is rejected: add the new line in the order first.
- Without the **Order lines** button, the order is read from the first row of the **Order Reference**
  column, which can hold the order number or its database id.
