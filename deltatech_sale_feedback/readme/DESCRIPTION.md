Asks customers to rate the products they bought, by e-mail, a few days after the invoice.

**Feedback e-mail per invoice.** The *Invoice: request feedback* e-mail template lists the lines of a
customer invoice, each with the product image, a link to the product page, the quantity and three
rating links (*Satisfied*, *Not satisfied*, *Highly Dissatisfied*). Section and note lines are shown as
headings.

**Rating on the product.** Each product line gets its own rating record on the product template, so
a click on a rating link records the customer's rating for that product through the standard
`/rate` page of Odoo.

**Scheduled sending.** The *Request Feedback* scheduled action (inactive at install) runs once a day
and sends the e-mail for the customer invoices dated a given number of days ago, 3 by default, only for
the companies with *Email feedback after sale* enabled, each with its own *Email Template Request
Feedback*. The
delay is read from the `sale.days_request_feedback` system parameter
(*Settings > Technical > Parameters > System Parameters*).

**Manual sending.** On customer invoices, *Actions > Request feedback* sends the e-mail for the
selected invoices.

**Links on the company website.** When no website domain applies to the invoice, the links in the
feedback e-mail are meant to use the company's *Website* address instead of `web.base.url`. The other e-mails are not changed by the module and keep the standard
Odoo base URL.

## Limitations

- The scheduled action picks the customer invoices of that date, posted or not.
