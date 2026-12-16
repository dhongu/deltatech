## 20.0.1.0.5 (2026-12-16)

- **Print Labels** on an *In pricelist* price change proposes the pricelist of the document, so the
  labels show the price just confirmed instead of the general sales price. When the documents target
  several pricelists, the pricelist must be chosen in the wizard before printing (#4112).

## 20.0.1.0.4 (2026-12-16)

- The **Shelf label with price** layout prints the currency of the label line (the currency of the
  selected pricelist) instead of the currency of the product: a price from an EUR pricelist was
  printed with the company currency symbol (#4111).

## 20.0.1.0.3 (2026-11-08)

- New module icon (ported from 19.0); the Apps Store main image shows it.

## 20.0.1.0.2 (2026-10-22)

- The price including taxes of the labels is computed by `deltatech_product_labels`, whose default
  layouts now print it too.

## 20.0.1.0.1 (2026-10-22)

- Migration to 20.0 (19.0.1.0.0 and 19.0.1.0.1): **Print Labels** button, layout **Shelf label
  with price** and the warehouse of the document proposed in the wizard.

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
