## 19.0.1.4.0 (2026-12-22)

- The shelf labels print the **price per unit of measure** (for example per kg or per l), computed from
  the net content set on the product (**Shelf label** group of the product form). It is printed next to
  the price with VAT, and not printed when it equals the selling price (Directive 98/6/EC, art. 3).
- New hook `_get_label_deposit()` on the label line: a bridge module returns the guarantee (for example
  the Romanian SGR), printed apart from the price. The base module has no deposit. Refs #4037.

## 19.0.1.3.6 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.3.5 (2026-11-27)

- A barcode that is not a valid EAN-13 is printed on the label as it is, in Code128. It was
  drawn as EAN-13, which recomputes the last digit: an internal code with a wrong check digit
  came out as a different code, sometimes another product's (5555500000372 printed as
  5555500000371), and a code with letters stopped the report.

## 19.0.1.3.4 (2026-11-12)

- The price of a new label line is computed as soon as the product is chosen, not only after
  printing.

## 19.0.1.3.3 (2026-11-12)

- Adding a new label line no longer fails when a price list is selected: the price is
  computed only after a product is chosen.

## 19.0.1.3.2 (2026-10-22)

- New flat module icon: printer with a label accent, on a transparent background.

## 19.0.1.3.1 (2026-10-22)

- Without a price list, the price on the labels uses the currency of the product (of its company).
- Consultant sheet: the label screenshots and texts show the price including VAT.

## 19.0.1.3.0 (2026-10-22)

- The default layouts (A4 3x8, 100x50, 40x25) print the price including taxes (VAT), with its currency
  and unit of measure, next to the product name, internal reference, lot and barcode: they can be used
  as shelf labels in the shop, in the warehouse or on the product. Without a price, no price is printed.
- The price including taxes (`price_incl`) moves here from `deltatech_price_change_label`; the price
  uses the currency of the price list chosen in the wizard.

## 19.0.1.2.0 (2026-10-22)

- New default layouts with their own paper format: A4 sheet of 3x8 labels (70x37 mm), and thermal labels
  of 100x50 mm and 40x25 mm, one label per page. The 100x50 layout no longer prints on an A4 page.
- The wizard proposes the layout printed last by the user; the first time, the A4 3x8 sheet.
- Preview for the ZPL (text) layouts: the labels are converted to PDF with the Labelary service, as for
  the AWB labels. The size of the label is set on the layout or read from its name (e.g. "40x30").

## 19.0.1.1.9 (2026-10-22)

- License changed from AGPL-3 to OPL-1, so the Terrabit modules under OPL-1 or LGPL-3 can depend on
  it (Odoo Apps does not allow them to depend on an AGPL-3 module). The module stays free.

## 19.0.1.1.8 (2026-10-17)

- Replaced the deprecated `t-raw="0"` directive with `t-out="0"` in the label layout, removing the deprecation warning logged at every print.

## 19.0.1.1.7 (2026-10-17)

- Replaces the obsolete `terrabit_product_labels`: on upgrade, a database that still has it installed marks it uninstalled, so Odoo no longer reports it as a module with an inconsistent state. Labels keep working from this module.

## 19.0.1.1.6 (2026-10-16)

- Fixed the barcode on the PDF labels: the image is now embedded as one valid SVG data URI; products without barcode or internal reference no longer break the print.
- Generated lot names are now printed on the labels of incoming transfers before the lots are created.

## 19.0.1.1.5 (2026-10-09)

- Apps Store banner (banner.json).

