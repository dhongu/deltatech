## 19.0.1.2.0 (2026-12-29)

- Change (#4092): the form code printed at the end of the *Declaration of
  Conformity* is set on the company (*Declaration of Conformity Form Code*)
  instead of being fixed in the report. A migration keeps the current code
  `F(PP 7.5/4.4.6-01)03` on the existing companies; new companies print no code
  until one is filled in.

## 19.0.1.1.1 (2026-12-26)

- Documentation: screenshots refreshed; the demo company has an obviously fictitious tax ID on the printed documents.

## 19.0.1.1.0 (2026-12-25)

- Fix (#4928): declarations are issued only for deliveries to customers and for
  posted customer invoices and sales receipts. Receipts, returns, internal
  transfers, vendor bills and credit notes show a message and create nothing.
  This applies to *Declaration of Conformity 2* too. Declarations already
  created from such documents are kept.
- Change (#4092): *Data Sheet* and *Technical Specification* are text fields, so
  they accept references like "TDS-14/2025". A migration keeps the values.
- Fix (#4092): the *Expiration Date* column of *Declaration of Conformity 2*
  prints the expiration date of the lot, not the best-before date.
- Fix (#4092): English wording of the printed declarations.
- Fix: *Declaration of Conformity 2* no longer fails when `sale_stock` is not
  installed; the sale order line is left out.
- The unused dependency on Manufacturing (`mrp`) was removed.

## 19.0.1.0.17 (2026-12-17)

- Fix: the `DC/` sequence is shared by all companies, so a declaration created
  in a company other than the one of the install gets a number instead of
  "New". A migration updates existing databases.
- Fix (#4092): printing declarations from an invoice no longer fails on lines
  without a product (free text) or on subsections; they get no declaration.
- Fix (#4092): *Declaration of Conformity 2* prints the NRC only when the field
  exists, so it no longer fails without `l10n_ro`.
- Fix: for a lot with an expiration date and no production date, the quality
  plan date prints the declaration date instead of staying empty.
- Romanian wording of the printed declarations corrected (diacritics, and the
  trade register number labelled as such instead of "CIF").
- Consultant sheet (`readme/FISA_CONSULTANT.md`), usage page and screenshots.

## 19.0.1.0.16 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

# 19.0.1.0.15 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

# 19.0.1.0.14

- Fix: printing the Declaration of Conformity from a lot or an invoice no
  longer fails for lots without a production date; the declaration date falls
  back to today, as on the delivery report.
- Fix: declarations generated from a lot, invoice or delivery belong to the
  company of the source document (or of the lot), are searched only within
  that company, and the report prints that company as issuer instead of the
  current company. The NRC line is printed only when the field exists.

# 19.0.1.0.13

- Own module icon, instead of the generic gears it had.

# Changelog

## 19.0.1.0.12 (2026-08-15)

- Fix: added the missing `stock_account` dependency. `report/report_dc.py`
  calls `account.move._get_invoiced_lot_values()`, which is defined in
  `stock_account` (and extended by `sale_stock`). The module only worked when
  another addon in the same database pulled `stock_account` in.
