## 20.0.1.0.2 (2026-12-25)

- Documentation: the consultant sheet refers to Odoo 20; the inventory valuation options and their default were checked
  on 20.0.

## 20.0.1.0.1 (2026-12-03)

- Tests: the vendor bill checks call `_post`, where the check lives, as on 19.0;
  `deltatech_invoice_receipt` overrides `action_post` on vendor bills and stops before posting.

## 19.0.1.0.0

- Initial version: the check on the source of storable product lines, moved here from
  `l10n_ro_stock_account_enhancement` so it can be used without the Romanian stock accounting
  localization. The setting is now per company and separate for customer invoices and vendor bills.
