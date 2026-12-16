This module pushes live product price changes to Point of Sale sessions that are already open.

Key features:

- Detects the changes of the sales price (`list_price`) and of the cost (`standard_price`) of a
  product available in POS, including a cost written directly on the variant (variant form,
  import, stock valuation).
- Pushes a live bus notification to every open POS session that sells the product, reusing the
  same channel pattern as `deltatech_pos_stock`. For a product shared between companies, each
  register receives the cost of its own company.
- The POS frontend merges the fresh price straight into the in-memory model, without a page
  reload: the next line put on the order has the new price.
- Without it, a register that stays open all day keeps selling at the old price until the
  cashier reloads the page.
