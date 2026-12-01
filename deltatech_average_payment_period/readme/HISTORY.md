## 20.0.1.0.8 (2026-12-01)

- Payment Date and Payment Days are always recomputed when a full reconciliation is created or
  removed. Odoo sets and clears `full_reconcile_id` on the lines with raw SQL, without triggering
  the recompute, so new reconciliations could leave the days empty and an undone reconciliation
  kept the old values. A line that is no longer fully reconciled now has no payment date and 0
  days. Moved from the customer module `terrabit_rsy`, which patched it locally.

## 20.0.1.0.7 (2026-12-01)

- The payment date of a fully reconciled line is now stored in `full_payment_date`. In Odoo 19,
  `account.move.line.payment_date` is a standard field ("Next Payment Date") and the module used
  to override it: the journal item form showed the due date instead of the payment date. The
  migration renames the column, so the stored dates are kept; the Average Payment Period report
  is unchanged (AVGPAY-004).

## 20.0.1.0.6 (2026-12-01)

- Average Payment Period report: the pivot view now shows Payment Days weighted by amount, like
  the graph. In Odoo 19 the pivot reads through `_read_grouping_sets`, which bypassed the weighting
  done in `_read_group` and showed the plain average of the lines (AVGPAY-003).

## 20.0.1.0.5 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 20.0.1.0.4 (2026-10-10)

- Fix AVGPAY-002: the *Average payment period* report (SQL view) selected the journal items of every company and had no company restriction, exposing invoices, payment history and amounts of other companies. The view now exposes `company_id` (query built with `SQL()`) and a global restriction `[('company_id', 'in', company_ids)]` is added in `security/ir.access.csv`.

## 20.0.1.0.3 (2026-10-01)

- Migration to Odoo 20.0: access rights in `security/ir.access.csv`.

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
