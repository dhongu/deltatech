## 20.0.1.3.7 (2026-12-25)

- Documentation: a fully paid quotation is confirmed even when it asks for an online signature and is not signed; the
  consultant sheet said it stayed a quotation. Screenshots refreshed.

## 20.0.1.3.6 (2026-12-05)

- Fixed SALEPAY-009: *Confirm* or *Add* with the amount 0 closed the wizard without any message
  and without recording anything; on a transaction waiting for the payment it also replaced its
  amount with 0. The wizard now asks for the amount (#4553).
- Corrected message: "The amount must be positive".

## 20.0.1.3.5 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.1.3.4 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 20.0.1.3.3 (2026-10-09)

- SALEPAY-008: the "Confirm Payment" wizard accepts again the payment provider of a parent company on an order of a branch, as Odoo does everywhere else for providers. Since 20.0.1.3.2 (SALEPAY-006) such an order, with a pending transaction on the parent company's provider, could no longer be confirmed ("The payment provider … belongs to another company than the order …"). A provider of an unrelated company is still refused.
- Port of 19.0.1.3.4.

## 20.0.1.3.2 (2026-10-04)

- SALEPAY-006 (security): through RPC, an internal user could create a "Confirm Payment" wizard with any transaction and call `update_transaction` on it, changing as superuser the amount, provider and payment method of another order's pending payment, or confirm it through an order they could access. The method is now private (`_update_transaction`), and every step of the wizard checks that the transaction belongs to the order, that the provider is of the order's company and that the payment method belongs to the provider. The normal use of the wizard from the order is unchanged; a custom code calling `update_transaction()` must call `do_add_payment()` instead.
- Port of 19.0.1.3.2 (dhongu/deltatech#3114). In 20 every payment method (brands and the "unknown" one included) belongs to a single provider, so the payment method check is `payment_method_id.provider_id == provider_id` instead of the provider's method/brand list plus the global `payment.payment_method_unknown`; the tests create the other-company provider without `state` and the foreign method on a second provider; `test_wizard_update_transaction` gives the wizard a payment method of the new provider (the method of the transaction, taken by default, belongs to the old one and is now refused).

## 20.0.1.3.1 (2026-10-01)

- Tests: the invoice payment tests sell a product without cost, so they no longer fail with "You can not sell below the purchase price." when `deltatech_sale_commission` is installed in the same database. Port of 19.0.1.3.1.

## 20.0.1.3.0 (2026-10-01)

"Confirm Payment" wizard (SALEPAY-002 to SALEPAY-005):

- SALEPAY-002: the payment date is kept. It goes in the transaction's state message, in a note on the order and, when the provider creates an accounting payment, as the date of that payment. The transaction is post-processed when it is confirmed instead of waiting for the cron, so the payment exists with that date right away.
- SALEPAY-003: the wizard takes over only a transaction still waiting for the money (draft or pending). A confirmed transaction is never cancelled or deleted any more: the wizard proposes the rest to pay and adds a new transaction for it. An order with an authorized payment is refused, the authorization is captured or voided at the provider.
- SALEPAY-004: whoever may change the order may confirm its payment. The wizard checks the write access on the order and writes the transaction as superuser, so a salesman without Invoicing rights no longer gets an access error; salesmen can read the transactions, and the action is shown to sales users only.
- SALEPAY-005: the post-processing of a transaction whose provider has no payment method line (wire transfer, "none": Odoo has no `account.payment.method` for them) creates no accounting payment instead of failing with "Please define a payment method line on your payment." every 10 minutes for 4 days. The quotation is confirmed (when it needs no online signature) and, with automatic invoicing, invoiced, as for the other providers; the accountant records the payment from the bank statement.
- Port of 19.0.1.3.0. The transactions are written with `payment_safe_write` and post-processed with `_post_process_with_lock`, the method Odoo 20 uses to confirm a transaction manually; the fallback payment method is the provider's own "unknown" one. The SALEPAY-005 rule is in `_should_create_payment`. In 20 the wire transfer has a payment method line (`account_payment_custom`, auto-installed), so a wire transfer confirmed in the wizard does get a payment, dated with the payment date; the rule applies to the providers that still have none ("none", or a wire transfer without `account_payment_custom`).

## 20.0.1.2.3 (2026-10-01)

- Consultant sheet (`readme/FISA_CONSULTANT.md`) with screenshots generated by `tests/test_screenshots.py`.
- The "Payment Status" group-by of the order search showed in English: the view term was missing from the translations.

## 20.0.1.2.2 (2026-10-01)

Migration to Odoo 20, with the 19.0 history up to 19.0.1.2.2 (SALEPAY-001 included):

- Payment link: `amount_max` is gone from `payment.link.wizard`; the wizard receives the amount already paid (`amount_paid`) next to what is left to pay.
- Confirm Payment wizard: payment transactions are written with `payment_safe_write` (required in 20); the provider list no longer filters on `state` (a disabled provider is archived in 20); the default payment method is the first active one of the provider, other than "unknown". A confirmed transaction that is removed is no longer "cancelled" first (Odoo refused it with a warning).
- Access rights in `security/ir.access.csv`.
- The 19.0.1.2.0 and 19.0.1.2.2 migrations are kept: they run only for a database upgraded to 20 from a version below them (e.g. 19.0.1.1.x) and are skipped otherwise. Checked on 20 from 19.0.1.1.6.

## 19.0.1.2.2 (2026-10-01)

- SALEPAY-001: the amount paid is computed in the order currency. The invoice side used the `*_signed` amounts (company currency) and compared them with the order total: a EUR 100 order invoiced at 5 RON/EUR and paid EUR 50 showed 250 paid, status `done`, and the payment link proposed 0. It now uses the invoice amounts in the invoice currency (negative for credit notes) and converts invoices and transactions in another currency at the document date.
- Migration: the orders in a currency other than the company's are recomputed; the SQL of 19.0.1.2.0 uses the invoice currency too.

## 19.0.1.2.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.2.0 (2026-09-23)

Brings back what 18.0.1.2.0 (#2469, #2482) added and never reached 19.0, and replaces the 19.0.1.1.5 amount rule:

- `payment_amount`, `payment_status` and `provider_id` are stored again, with the full dependencies (transactions and invoices), so the order list can filter, group and sort on them in SQL. The Python search method is gone.
- **Amount paid = max(amount paid on the posted invoices, amount of the confirmed transactions).** A transaction confirmed on a provider without a journal (e.g. Shopify card) has no accounting payment and reaches the invoice only when the processor's settlement is reconciled, so the data cannot tell whether it is already in the invoice amount. 18.0 subtracted it (card 382 + payment link 44 showed 44); 19.0.1.1.5 added it (a settled card order showed twice its total). The maximum is right in both cases; it only underestimates an unsettled card payment completed by a manual payment on the invoice.
- New `pending` status for orders whose transactions are waiting on the provider (bank transfer, 3-D Secure...); until now they showed as `initiated`.
- The displayed provider follows the most relevant transaction: done, then authorized, pending, cancelled, then the last one.
- An order is `done` when the amount paid reaches its total within the currency rounding.
- Search filters for every status (without, initiated, pending, authorized, partially paid, paid, cancelled), a "Payment Status" group-by, and colour decorations on the form.
- The payment link proposes what is left to pay on the order (total minus the amount paid); it used to propose 0 once an invoice existed.
- Migration: the three fields are computed in SQL, set-based, before the registry loads (seconds instead of an ORM recompute of every order), for databases coming from 18.0 as well as from 19.0.1.1.x. Only the rows that change are written, and the receipts that `deltatech_sale_store` adds to `invoice_ids` are included. Checked against `_compute_payment` order by order, and on a 470,000-order database: 26 s for the whole module update, 0 differences on a random sample.

## 19.0.1.1.6 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.

## 19.0.1.1.5 (2026-09-23)

- Fix: "Amount Payment" on the sale order dropped confirmed transactions that never produced an accounting payment once the invoice had any amount paid. `_compute_payment` added the amount paid on the invoice and then subtracted every post-processed transaction of that invoice, assuming its amount was already in the invoice. A transaction confirmed on a provider without a journal (e.g. orders imported from Shopify, paid by card) has no `payment_id`, so it simply vanished from the total: an order paid 382 by card at checkout plus 44 through a payment link showed 44 instead of 426, with status `partial`. Only transactions that have a `payment_id` are subtracted now.
