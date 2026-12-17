## 20.0.1.1.8 (2026-12-07)

- Consultant sheet: the manifest declares `"consultant_sheet": "simple"` (a sheet without
  screenshots), as on 19.0. No code changes.

## 20.0.1.1.7 (2026-12-07)

- Odoo Apps: the module author is "Terrabit, Dorin Hongu". No code changes.

## 20.0.1.1.6 (2026-11-06)

- Port of 19.0.1.1.4: in the XLSX summary, the order reference, product code and line
  description are always written as text; a value starting with "=" is no longer stored
  as an Excel formula. The limitation is removed from the description.

## 20.0.1.1.5 (2026-11-03)

- Description, summary and banner rewritten after the code: the orders must
  share one vendor and go in a single email to that vendor; the action is
  **Actions > Send Email**; the same-vendor requirement is documented under
  Limitations, together with the XLSX text cells starting with "=", which are
  written as formulas on 20.0.

## 20.0.1.1.4 (2026-10-22)

- Listed on Odoo Apps as *Purchase Orders Bulk Email with XLSX* (was *Purchase: Send Multi Orders by Email with XLSX*), with the same title on the Apps banner.
  The technical name `deltatech_purchase_mail` does not change.

## 20.0.1.1.3 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 20.0.1.1.2 (2026-10-02)

- Fix the batch email: the orders became "sent" when the composer was opened, even if the email was never sent. Now nothing changes when the composer opens; when the email is really sent, each order gets a note with the email and its own attachments (the summary and its PDF) and the RFQs are marked as sent. Previously only an internal "RFQ prepared" note was left on the order. The test no longer needs `stock` to run.

## 20.0.1.1.1 (2026-10-02)

- Migration to Odoo 20.0: access rights in `security/ir.access.csv`, attachments
  stored as raw bytes, `t-out` in the email template, XLSX description taken from
  the line label (product + description).

## 19.0.1.1.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
