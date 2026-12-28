Keeps the shelf labels of each store in line with the price at the cash register, and prints them.

**Queue of labels to print.** For each **label store** (locations, product categories, price list,
language, layout), the queue lists the labels that no longer match the product, with the reason, the
printed price and the new one. A label comes in the queue when one of these changes:

- the sales price or a rule of the price list of the store, including the price lists it is based on;
- the **start and the end of a dated rule** (a promotion), without anybody editing anything;
- the name, the internal reference, the barcode, the taxes or the price per unit of measure.

The line closes by itself when the value is back to the printed one. The queue is off until a label store
is started. Saving products or importing a large price list is not slowed down: the prices are computed in
batches by a scheduled action.

**Labels of a price change document.** The **Print Labels** button of the price change document opens the
product labels wizard of `deltatech_product_labels` with one line for each product of the document.

On a price change of type *In pricelist*, the wizard proposes the pricelist of the document, so the
labels show the price confirmed in that pricelist instead of the general sales price.

The module adds the **Shelf label with price** layout (product name, price including taxes in the
currency of the selected price list, price per unit of measure, deposit, code and unit of measure), proposed by default; any other label layout can be chosen.

The module installs by itself when both `deltatech_price_change` and `deltatech_product_labels`
are installed.
