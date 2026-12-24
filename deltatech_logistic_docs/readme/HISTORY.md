## 20.0.1.0.6 (2026-12-24)

- Fix (LOGDOCS-001): on a receipt, the *Documents* button looked for the main attachment of the sale order's invoices
  instead of the purchase order's bills. It now shows the main attachment of the vendor bills.
- Original vendor bill report: a bill without a main attachment now prints the
  PDF or image found on the bill, its purchase orders or its receipts, in this
  order (issue #3521). XML and other unprintable files are skipped, and in a
  batch each bill gets its own document. Files sent by the company's own users (the
  purchase order mailed to the vendor) are never taken, and a main attachment that cannot
  be printed falls back to the flow. Print → Original Bills is offered on such bills too.
- On a selection of more than 20 bills, Print → Original Bills is offered without
  looking for a document on each bill, to keep the menu fast.
- The Download button on the attachment card no longer covers the date.
- Consultant sheet (readme/FISA_CONSULTANT.md), USAGE.md and screenshots.

## 20.0.1.0.5 (2026-11-03)

- Description, summary and banner rewritten after the code: the module adds a
  Documents smart button on orders, transfers and invoices; there is no central
  Logistics Documents menu and no tagging.

## 20.0.1.0.4 (2026-10-01)

- Migration to Odoo 20.0: attachment content read through `raw` instead of the removed
  `datas` field; Font Awesome icons replaced with the Odoo 20 `icon` names.

## 19.0.1.0.4 (2026-09-29)

- Own module icon, instead of the generic gears it had.
