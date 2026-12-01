## 19.0.1.0.7 (2026-12-01)

- The payment date of a fully reconciled line is now stored in `full_payment_date`. In Odoo 19,
  `account.move.line.payment_date` is a standard field ("Next Payment Date") and the module used
  to override it: the journal item form showed the due date instead of the payment date. The
  migration renames the column, so the stored dates are kept; the Average Payment Period report
  is unchanged (AVGPAY-004).

## 19.0.1.0.6 (2026-12-01)

- Average Payment Period report: the pivot view now shows Payment Days weighted by amount, like
  the graph. In Odoo 19 the pivot reads through `_read_grouping_sets`, which bypassed the weighting
  done in `_read_group` and showed the plain average of the lines (AVGPAY-003).

## 19.0.1.0.5 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 19.0.1.0.4 (2026-10-09)

- Average Payment Period report: company field and company record rule, users
  only see journal items of their active companies (AVGPAY-002).

## 19.0.1.0.3 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
