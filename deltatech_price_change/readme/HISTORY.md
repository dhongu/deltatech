## 20.0.1.2.6 (2026-12-16)

- The documents created per location at confirmation no longer count the stock of the child
  locations: with nested internal locations, the child stock was counted both in the parent's
  document and in its own. The quantity of a document with a location is now the stock placed
  directly in that location (#4109).

## 20.0.1.2.5 (2026-12-16)

- The line quantity follows the warehouse and location of the document: changing them on a draft
  recomputes the quantities and amounts, and the confirmation takes the stock at that moment.
  Warehouse and location are read-only once the document is done (#4108).

## 20.0.1.2.4 (2026-12-16)

- Type *In pricelist*: confirming the document replaces only the ordinary fixed price of the
  product (minimum quantity at most 1, same validity dates); the quantity tiers and, for a
  product, the rules of its variants are kept (#4107).

## 20.0.1.2.3 (2026-11-08)

- New module icon (ported from 19.0); the Apps Store main image shows it.

## 20.0.1.2.2 (2026-10-26)

- The "Price History" button also works on the product variant form: the method exists on
  `product.product` too, otherwise installing `website_sale` with `hr_expense` failed.

## 20.0.1.2.1 (2026-10-22)

- Migration to 20.0, with the changes of 19.0.1.2.0 and 19.0.1.2.1: daily log of the list price
  changes, document type "From price changes", report with prices excluding and including taxes,
  Romanian translation and consultant sheet. Access rights moved to `ir.access`.

## 19.0.1.2.1 (2026-10-22)

- Romanian translation of the new log, document type, buttons and report columns; typo fixed in
  "Valoare diferență".
- The report is titled "Price Change Minutes no." and shows the total difference including taxes
  (the debit of 371 for the stores kept at sale price); the price columns say "excl. Taxes".
- Short column titles in the document lines and in the log list, which were cut off; the form title
  shows only the document number.
- Consultant sheet (`readme/FISA_CONSULTANT.md`) with screenshots.

## 19.0.1.2.0 (2026-10-22)

- Migration to 19.0.
- New log of the list price changes (`product.price.change.log`): one line for each product and
  day, from the price of the previous day to the current price; a change back to the previous price
  removes the line. Shown in *Sales > Products > List Price Changes* and on the product form.
- New document type *From price changes*, with the **Load Price Changes** button: brings in the
  logged changes not yet taken by another document, so the price change minutes can be printed
  after the prices were changed directly on the products.
- The prices written by a confirmed *In product* document are not logged again.
- The report shows the prices including taxes, the totals and the signatures, and the change date
  for the documents made from the log.
- The document gets its number at confirmation for all types; before, only the *In pricelist*
  documents were numbered and the others stayed `/`.
- The price change report of a variant listed the lines of the template with the same id as the
  variant; it now lists the lines of the variant.
- Salespersons can read the price change documents; before, only the sales managers had access.
