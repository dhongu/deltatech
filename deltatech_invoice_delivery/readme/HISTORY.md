## 20.0.1.0.7 (2026-12-25)

- Documentation: screenshots taken on Odoo 20, labels *Reset to Draft* and *Deliver (1 step)* as in the interface.

## 20.0.1.0.6 (2026-12-21)

- [FIX] The generated sale order lines keep the analytic distribution of the invoice lines. With a mandatory
  analytic plan, the order confirmation (and so the invoice posting) no longer fails (#4205).

## 20.0.1.0.5 (2026-12-21)

- [FIX] The sale order generated from the invoice keeps the invoice tax mode (`document_tax_mode`). A tax-included
  invoice (121 = 100 + 21) no longer becomes an order that taxes the gross price again (146.41) (#4203).

## 20.0.1.0.4 (2026-12-21)

- [FIX] A foreign currency invoice no longer turns its prices into amounts of another currency. The sale order
  takes the customer's pricelist when it is in the invoice currency, else another pricelist in that currency,
  and then it is in the invoice currency. Without such a pricelist, the order is in the company currency and
  the prices are converted at the invoice date. Before, the order took the currency of the customer's
  pricelist and kept the invoice prices as numbers, so 100 EUR became 100 USD (#4204).

## 20.0.1.0.2 (2026-12-03)

- [DOC] Consultant sheet (`FISA_CONSULTANT.md`) with screenshots and the demo animation; usage guide with images;
  the warehouse option in the configuration guide uses the label of Odoo 20 (*Deliver in 1 step (ship)*).

## 20.0.1.0.1 (2026-12-03)

- [FIX] The delivery is also generated when the invoice is validated through the native batch validation or its confirmation wizard (they call `_post` directly, bypassing `action_post`). A future dated invoice that is only scheduled is not delivered until it is really posted (#3538).

## 19.0.1.0.0 (2026-10-12)

- Migrated to Odoo 19.
- The flow is enabled per sales journal (*Delivery from invoice*). Up to 18.0 it ran on every customer
  invoice; when upgrading, the option is checked on all the sales journals, so the behaviour stays the same.
- The discount of the invoice line is copied to the sale order line, and the order line stays linked to the
  invoice line.
- The lines without a sale order always go to a new order. Up to 18.0 they could be added to an existing order
  of the customer, which was then not delivered.
- The delivery keeps the reserved quantities: every move with a demand is delivered in full. The 18.0 code
  deleted the moves that already had a quantity, so those products were not delivered.
- When the stock is not enough, the message lists each product with the available and the requested quantity.
- The delivery is refused, with a clear message, for warehouses that deliver in more than one step.
- A negative quantity is returned by the standard Odoo 19 flow; the custom stock rule override was removed.
- The delivery takes the accounting date of the invoice, so that the sale and the cost of the goods sold
  fall in the same period.
- Own module icon, in the flat style of the other invoice modules, instead of the generic gears.
