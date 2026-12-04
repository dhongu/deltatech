On a product with variants, what tells two variants apart on screen is the attribute
values in their name — `Apples (Gala Mast, 70/75 mm)`. Standard Odoo, however, searches
only the template name, the internal reference and the barcode. Typing the variety or
the size into a product field on a sales or purchase order line therefore returns
nothing, and the operator has to open **Search more…** and scroll a list ordered by
database id.

This module makes the values searchable on every field that picks a product variant (purchase
order lines, stock moves, the *Product Variant* column of sales order lines) and in the list
filters that look up a product, such as the *Product* filter of the order lists. On a sales order,
the default *Product* column picks the product template: typing a value finds the template that
carries it, and the variant is then chosen in the product configurator.

Key business benefits:

- **Fewer wrong lines.** The operator finds the variant by the words printed on the
  goods — variety, size, grade — instead of picking from a list where only the position
  differs.
- **Same list wherever a variant is picked.** A variant found by attribute is found the same
  way on every variant field, so purchasing and the warehouse stop seeing different results for
  the same query.
- **Words can be mixed.** Every word typed has to match somewhere — the name, the
  reference or one of the values — so `apples gala 80` narrows down in one go, without
  any single field holding all three words.
- **Noisy attributes can be left out.** An attribute whose values are too generic to
  search on (a grade named `1/5`, a colour named `2`) can be excluded, so it does not
  flood the results.
- **No cost on searches that already worked.** On the product field of an order line,
  standard Odoo answers first and the extra lookup runs only when it left the page unfilled.
