## 19.0.1.0.7 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.6 (2026-12-04)

- Original vendor bill report: a bill without a main attachment now prints the
  PDF or image found on the bill, its purchase orders or its receipts, in this
  order (issue #3521). XML and other unprintable files are skipped, and in a
  batch each bill gets its own document. Files sent by the company's own users (the
  purchase order mailed to the vendor) are never taken, and a main attachment that cannot
  be printed falls back to the flow. Print → Original Bills is offered on such bills too.
- Receipts of purchase orders now see the main attachment of the order's bills.
- On a selection of more than 20 bills, Print → Original Bills is offered without
  looking for a document on each bill, to keep the menu fast.
- The Download button on the attachment card no longer covers the date.
- Consultant sheet (readme/FISA_CONSULTANT.md), USAGE.md and screenshots.

## 19.0.1.0.5 (2026-11-03)

- Description, summary and banner rewritten after the code: the module adds a
  Documents smart button on orders, transfers and invoices; there is no central
  Logistics Documents menu and no tagging.

## 19.0.1.0.4 (2026-09-29)

- Own module icon, instead of the generic gears it had.
