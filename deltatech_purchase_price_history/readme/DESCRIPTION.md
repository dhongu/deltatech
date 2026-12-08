Features:

- Minimum, maximum and average purchase prices from the last 12 months are displayed in the Purchase tab of the
  product form.
- The values are stored and computed daily by a scheduled action, which can also be run manually.
- The values are computed from the product lines of posted vendor bills, by accounting date: the line amount
  without taxes, after discount, divided by the quantity converted to the unit of measure of the product.
  Vendor credit notes and lines with a zero or negative amount are not taken into account.
- A product without vendor bills in the last 12 months is reset.
- The values are per product, not per variant: all the variants of a product are computed together.
- The values are per company, in the company's currency: each company sees only its own bills.
- The average is the simple average of the bill lines, not weighted by the quantity.
