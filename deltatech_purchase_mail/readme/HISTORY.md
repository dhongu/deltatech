## 19.0.1.1.7 (2026-12-07)

- Odoo Apps: the module author is "Terrabit, Dorin Hongu". No code changes.

## 19.0.1.1.6 (2026-11-03)

- Description, summary and banner rewritten after the code: the orders must share one
  vendor and go in a single email to that vendor; the action is **Actions > Send
  Email**; the same-vendor requirement is documented under Limitations.

## 19.0.1.1.5 (2026-10-22)

- Listed on Odoo Apps as *Purchase Orders Bulk Email with XLSX* (was *Purchase: Send Multi Orders by Email with XLSX*), with the same title on the Apps banner.
  The technical name `deltatech_purchase_mail` does not change.

## 19.0.1.1.4 (2026-10-16)

- Fix the XLSX summary: an order reference, product code or line description starting with "=" was stored as an Excel formula in the file sent to the vendor. These columns are now always written as text.

## 19.0.1.1.3 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.1.2 (2026-10-02)

- Fix the batch email: the orders became "sent" when the composer was opened, even if the email was never sent. Now nothing changes when the composer opens; when the email is really sent, each order gets a note with the email and its own attachments (the summary and its PDF) and the RFQs are marked as sent. Previously only an internal "RFQ prepared" note was left on the order. The test no longer needs `stock` to run.

## 19.0.1.1.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
