In the online shop every size and colour has to be chosen and added to the cart one by one. Companies that order the
same article in many variants need one screen for all of them.

This module shows an order grid on the product page: the values of the first attribute are the columns, the others are
the rows, and every cell has its own quantity. One button adds all the quantities to the cart.

- **Turned on for the whole website or for each product**, from the settings or from the product form.
- **Price of each variant** in the cell, computed with the pricelist and taxes of the visitor, when the variants do not
  all cost the same.
- **Unavailable variants** are marked: archived, excluded or not for sale (*n/a*) and out of stock.
- **The rules of the shop still apply** to each line: available stock, minimum quantity of the product, and the
  multiple quantities of `deltatech_sale_multiple_website`.
- **No JavaScript**: the grid is a plain form and works on mobile too.

The grid is shown for products with up to 300 combinations, whose attributes create the variants instantly. The other
products keep the variant selector.
