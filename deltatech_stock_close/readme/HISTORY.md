## 19.0.1.1.6 (2026-12-04)

- Retired (`installable: False`). The Valuation Active flag comes from the
  `stock.valuation.layer` era, where closed layers were archived after an opening balance was
  posted. Since Odoo 19 the valuation lives on the stock move and closing creates no opening
  balance, so the *Only active* storage sheet drops the history from the initial stock and no
  longer matches the real stock or the 3xx balance. The filter was also injected with `replace`
  into the SQL of the OCA report. Use the period filter of the storage sheet
  (`l10n_ro_stock_sheet`) instead.

## 19.0.1.1.5 (2026-11-30)

- The storage sheet with **Only active** now raises an explicit error when the SQL of the base report
  no longer contains the expected location predicates, instead of silently ignoring the filter
  (dhongu/deltatech#3965).

## 19.0.1.1.4 (2026-10-23)

- Tests: the backdated test receipts flush the pending ORM values before the raw SQL
  update of their date. Flushed afterwards, the date written by the validation could
  overwrite the backdated one, so the storage sheet and close tests failed at random
  in the full CI run.

## 19.0.1.1.3 (2026-10-17)

- Stock moves can now be closed from the interface: the *Inventory > Operations > Adjustments >
  Close Stock Moves* wizard closes the done moves up to a date, and the **Valuation Active** column
  and the **Closed** filter are on the stock move list (dhongu/deltatech#3473).
- The storage sheet with **Only active** now also leaves out moves closed in the same transaction.

## 19.0.1.1.2 (2026-10-10)

- Apps Store page: description written from the code (the "close at date" feature, which the module
  does not have, removed; the Valuation Active flag and the Only active option of the storage sheet
  described), Configuration and Usage added, and the Romanian translation in its own tab
  (`readme/*.ro.md`). Known bugs in `readme/bugs.md`. English summary; banner aligned.
- Module name: "Stock Close" (was "Deltatech Stock Close"), without the brand name and the same as the
  banner.

# 19.0.1.1.1

- Own module icon, instead of the generic gears it had.

# Changelog

## 19.0.1.0.0

- Port to Odoo 19.0 from 18.0.
- Uses `check_access("read")` (the deprecated `check_access_rights` was removed
  in favor of the merged `check_access` method).
