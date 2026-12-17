This module helps finance and sales teams quickly generate structured installment
payment terms in Odoo, eliminating the need to manually create each payment line.
Instead of building a payment schedule line by line, users fill in a simple wizard
and the system generates the complete term with the correct advance, number of
installments, and due dates automatically.

**✨ Key features:**

- **Rate generation wizard** — a single form (name, type, advance amount/percentage,
  number of installments, day of the month) generates a full `account.payment.term`
  schedule in one click.
- **Percentage and fixed-amount modes** — supports both percent-based and fixed-value
  installment plans; the last line takes the remainder, so rounding differences are absorbed
  and the percentages always add up to 100%.
- **Rates on a chosen day of the month** — the advance is due on the invoice date and each rate on
  the selected day of the following months, through an **Extra Months** offset on the payment term
  lines.
- **Installment indicator on invoices** — the `In Rates` computed field on
  `account.move` flags invoices whose payment term contains more than one line,
  allowing easy filtering and reporting.
- **Installment indicator on sale orders** — same flag (`Sale in Rates`) on
  `sale.order` so the sales team can identify orders with split payment terms at a
  glance.
- **Rates at a glance** — a **Rates** smart button on customer invoices lists the receivable
  lines of the invoice, one per rate, with due date and residual; on the partner form it lists
  the open rates of the partner's posted invoices.
- **Wizard in the Actions menu of Sale Orders and Invoices** — the wizard can also be started
  from the Actions menu of sale orders and invoices; it then creates a new payment term, to be
  selected on the document.
