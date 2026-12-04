Adds an **Import Lines** button on requests for quotation (draft and
sent purchase orders) that loads the order lines from a file with the
wizard of `deltatech_import_lines`.

- Besides the internal reference, barcode and name, products can be
  matched by **Vendor Product Code**: the code from the vendor
  pricelist of the order vendor (or of its company), in the order
  company.
- Only products that can be purchased are matched.
- The unit price comes from the vendor pricelist, as for a line added by
  hand, unless the row has a price in a column mapped on **Unit Price**.
  A **Discount (%)** column only sets the discount; the discount of the
  vendor pricelist line is not applied to the imported lines.

Installed automatically when both Purchase and `deltatech_import_lines`
are installed.
