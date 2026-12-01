Tracks how long customers and suppliers actually take to pay, giving finance teams a concrete measure of cash-collection and payment efficiency.

For each fully reconciled line of a customer invoice or vendor bill, the module stores the date of the payment that closed it and the number of days elapsed since the accounting date of the invoice. An **Average Payment Period** report (pivot and graph) is added to the Accounting/Invoicing **Reporting** menu, so managers can compare partners at a glance. Unpaid and partially paid invoices are not included.

**✨ Key features:**

- **Payment Date** — the date of the reconciliation counterpart line (the payment, or the credit note) that fully settled the invoice line, stored on each `account.move.line` and shown on the journal item form.
- **Payment Days** — difference in days between the accounting date of the invoice and the payment date.
- **Plain Payment Days** — the same value, limited to posted customer invoices and vendor bills (credit notes excluded), averaged without weighting.
- **Average Payment Period report** — pivot and graph views (menu: Accounting > Reporting > Average Payment Period), grouped by partner by default; searchable by partner, reference and date, with groupings by partner and date (journal or account through a custom group).
- **Amount-weighted average** — in both the pivot and the graph, Payment Days is averaged as `sum(amount × days) / sum(amount)`, so a large invoice weighs more than a small one.
