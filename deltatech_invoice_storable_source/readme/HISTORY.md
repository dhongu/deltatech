## 19.0.1.0.2 (2026-12-26)

- Documentation: the *Credit Note* button has the Romanian label of the interface.

## 19.0.1.0.1 (2026-12-01)

- Tests: the vendor bill checks call `_post` directly, so they also pass when
  `deltatech_invoice_receipt` is installed (its `action_post` creates a draft purchase order
  for the storable lines and stops before posting).

## 19.0.1.0.0 (2026-11-24)

- Initial version: the check on the source of storable product lines, moved here from
  `l10n_ro_stock_account_enhancement` so it can be used without the Romanian stock accounting
  localization. The setting is now per company and separate for customer invoices and vendor bills.
