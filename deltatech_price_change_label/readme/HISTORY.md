## 19.0.1.1.0 (2026-12-27)

- New queue **Labels to Print**: for each **label store** (locations, categories, price list, language,
  layout), the shelf label comes in the queue when the price, the name, the reference, the barcode, the
  taxes or the price per unit of a product change. The changes of the price list rules are followed too,
  and so are the start and the end of the dated rules, which no document records.
- A line closes by itself when the value is back to the printed one. The labels are printed from the
  queue with the wizard of `deltatech_product_labels`, in the language of the store, and marked as printed.
- The feature is **off** until a label store is started; without a running store nothing is recorded. The
  saved products and rules are only noted; the prices are computed in small batches by a scheduled action.
- The **Shelf label with price** layout prints the price per unit of measure and the deposit, when the
  product has them, and the currency of the chosen price list instead of the one of the product.
- A label links only products and locations of the company of its store, or shared between companies.
- Refs #4039.

## 19.0.1.0.3 (2026-10-23)

- New module icon and main image for the Odoo Apps Store (banner).

## 19.0.1.0.2 (2026-10-22)

- The price including taxes of the labels is computed by `deltatech_product_labels`, whose default
  layouts now print it too.

## 19.0.1.0.1 (2026-10-22)

- New label layout **Shelf label with price**: product name, price including taxes, code and unit
  of measure. The labels layouts of `deltatech_product_labels` print no price, so the labels of a
  price change could not show the new price. It is proposed by default when the wizard is opened
  from a price change document.
- The wizard proposes the warehouse of the document; before, it proposed the main warehouse of the
  first company.
- Romanian translation.

## 19.0.1.0.0 (2026-10-22)

- Initial version: **Print Labels** button on the price change document, which opens the product
  labels wizard with the products of the document.
