# Changelog

## 20.0.3.10.1 (2026-12-31)

Forward-port of 19.0.3.13.1.

- Technical: the journal entry of the advance is created in its own method, so that another module can link the
  cash move which already paid it (`deltatech_expenses_pos`, #4016). No change in use.

## 20.0.3.10.0 (2026-12-28)

Forward-port of 19.0.3.13.0.

- **Justification deadline** of the cash advance (Decree 209/1976 art. 29), from the new **Advance Type**: 4
  working days from the advance for expenses in the locality, 3 from the return for a travel, 4 from the end of a
  protocol action. Weekends and the public holidays of the company working schedule are not counted. The overdue
  advances have a banner, a **Deadline Exceeded** filter and a daily activity for the responsible user.
- **New advance over an unjustified one** (art. 30): when the employee has another open advance or a debit balance
  on 542, the expense report shows a warning. The company can choose to block the new advance instead
  (*Accounting > Configuration > Settings > Expenses Deduction*), except for the cases allowed by law, checked on
  the report with their reason.
- The expense report has a chatter. The advances existing on update get no deadline until their type is chosen.

## 20.0.3.9.1 (2026-12-23)

- Fix: an advance in foreign currency revalued at month end (`l10n_ro_currency_revaluation`) is now
  settled against its revalued amount. Before, the expense report booked the exchange difference
  from the rate of the advance: the gain or loss was recorded twice and 542 kept a balance in
  company currency (#4844). Reports validated earlier are not changed. If an advance is entered after
  the revaluation of its month, redo that revaluation first: cancel it, delete it, create a new one.

## 20.0.3.9.0 (2026-12-08)

Forward-port of 19.0.3.12.0, 19.0.3.12.1, 19.0.3.12.2, 19.0.3.12.5 and 19.0.3.12.6.

- New expense line type **Per Diem**: no receipt and no VAT, it is booked on validation as Dr per diem
  account (625 by default, taken from the report) = Cr 542 with the employee as partner, in the same
  entry as the per diem of the header. The lines add up to **Total Diem** and, with a company card,
  to the amount owed to the employee. Receipts and supplier payments are unchanged (ticket 09924).
- The per diem entry debits the header per diem as included in **Total Diem** (without the Per Diem
  lines) instead of days × daily rate, so it stays balanced with the 542 credit when a module takes a
  part out of the report (the taxable per diem paid through payroll by
  `l10n_ro_expense_allowance_payroll`).
- Moving a **supplier payment allocation** to a line of a done or cancelled deduction is refused, as
  on create: the destination deduction is now checked as well as the source one (#3975).
- The totals of an expenses deduction (**Total Amount**, **Vouchers Amount**, **Total Diem** and
  **Difference**) now depend on the tax and subtotal amounts of the lines, so editing the amount of an
  existing line no longer leaves stale totals in the cache of the same transaction.
- **Invalidate** by an expense accountant without full accounting rights: in 20.0 the review check of
  reviewed entries is in `account` and is skipped under `sudo()`, which `invalidate_expenses` already
  uses, so the 19.0 context key is not needed; a test now covers it (document review on, Billing-only
  expense accountant, reviewed entries).

## 20.0.3.8.4 (2026-12-03)

- Fix: the 19.0.3.0.0 migration from partners to employees now works per deduction company: the
  employee is searched and created in the company of the deduction and the update only touches the
  deductions of that company, instead of giving one employee to the deductions of all companies
  that share a work contact (#3385).

## 20.0.3.8.3 (2026-11-21)

- Button icons use Odoo 20 Material Symbols names instead of Font Awesome classes, which Odoo 20 no longer styles: the buttons showed fragments of the icon name instead of the icon.

## 20.0.3.8.2 (2026-11-20)

Forward-port of 19.0.3.12.4.

- An expense entered with the **gross receipt amount** and a single percentage tax excluded from price
  keeps the receipt total: the one-cent rounding difference between the rounded base and the recomputed
  VAT is absorbed in the VAT of the draft receipt, so a settlement with an advance equal to the receipt
  no longer generates a cash move for a non-existent difference. Open settlements are recomputed on update.

## 20.0.3.8.1 (2026-11-20)

Forward-port of 19.0.3.12.3.

- An **Employee** without any accounting group can create and open an expenses deduction again: the
  default cash/diem journal, the settlement mode change and the currency of the journal no longer need
  read access to journals (no more "You are not allowed to access 'Journal'"), and the form hides the
  journal fields from those without accounting rights. The employee gets no extra rights.

## 20.0.3.8.0 (2026-11-05)

Forward-port of 19.0.3.9.0 – 19.0.3.11.0.

- A **Supplier Payment** line takes the payable account of the supplier (401), set from the
  partner and read-only; an **Expense** line keeps the default expense account, chosen by the
  accountant. A supplier payment line has no VAT: the taxes cannot be filled in and are ignored, as
  the bill paid already has its VAT booked. The amount paid is the total of the line.
- The **Expenses Deductions** counter on the employee (`expenses_deduction_count`) is restricted to HR
  users, like the company card journal: users without HR rights (website, PoS) got an access error
  when reading an employee.
- New journal option **Advance and Settlement via Bank Statement / Cash Register** (cash, bank or
  company card journal, Journal Entries tab). An expense report takes it from the journal of its
  settlement mode (the card journal for Company card, the payment journal otherwise) and stores it:
  reports in Draft follow a change of the journal option, reports in Advance or Done keep their flow.
  The same company can thus settle cash advances on the expense report and company card advances
  through the bank statement. In this variant the expense report books only the expenses, always on
  542 with the employee as partner (receipts, supplier payments, per diem), whatever the settlement
  mode. It posts no advance, no refund, no extra payment and no exchange difference on 542: the money
  handed to the employee and the refunds are recorded from the cash register or the bank statement,
  reconciled on 542. The report has no Advance step: it is validated from Draft, gets its number then
  and ends in Done; the status bar shows only Draft and Done, and the settlement lines are labelled
  "Decontare cheltuieli".
- In this variant, an expense report in a foreign currency is validated only on a 542 account in that
  currency (account currency set), so that the monthly revaluation revalues the balance of the
  employee; a report in the company currency only on a 542 account without currency. Changing the
  currency proposes the matching expense journal.
- Smart button **Balance 542** on the expense report: the balance of the employee on the 542 account
  of the report (in the account currency for a 542 in a foreign currency); it opens the 542 ledger of
  the employee, posted entries with the cumulated balance. Users without accounting read rights see
  the balance as a field, without the link. In 20.0 the standard cumulated balance is computed only on
  a ledger of one account without other filters, so the 542 ledger of the employee has its own
  cumulated balance column (`expenses_cumulated_balance`).
- The advance date is today by default. Search filters **Advance** and **Done** on the expense
  reports. The title of a draft expense report is translated.
- Migration (database coming from 19.0 before 19.0.3.11.0): on a company that had the option in the
  settings, it is set on its cash, bank and card journals, and its expense reports keep the variant
  they were created with.
- Consultant sheet and screenshots: journal option, balance button, 542 ledger, year-end
  reclassification of a credit balance on 542 to 4281.

## 20.0.3.7.0 (2026-10-29)

- A supplier payment line can name the bills it pays (button on the line, **Bills Paid**): for
  each bill, the allocated amount (by default its amount due, at most the unallocated part of the
  payment). On validation the entry Dr 401 = Cr 542 has one 401 line per bill, reconciled only with
  that bill, so the bill becomes paid or partially paid and shows the payment with the report
  number. Bills in the currency of the report are settled in that currency; the exchange
  difference goes to 665/765. Invalidating the report undoes the reconciliations.
- The unallocated part of a supplier payment is a supplier advance and is still reclassified
  Dr 4092 = Cr 401, as when no bill covers the payment.
- Without bills named on the line, the payment settles the oldest open bills first (by due date);
  it used to settle the newest bill first (forward-port of 19.0.3.7.1).
- The 401 line of a supplier payment is booked on the supplier company (commercial partner): a
  line entered with a contact person of the supplier did not find the company's bills.

## 20.0.3.6.1 (2026-10-27)

- The company card journal on the employee is restricted to HR officers: users
  without HR rights (e.g. the PoS cashier) got an access error when reading
  employees, as the field was prefetched from the public employee profile.

## 20.0.3.6.0 (2026-10-27)

- Settlement mode on the expense report: **Cash** (as before), **Bank transfer
  (personal card)** or **Company card**.
  - Bank transfer: the advance and the difference go through the bank journal,
    on the outstanding payments / receipts account of its payment method
    (5125), so they are matched with the bank statement lines instead of being
    posted twice on 5121 (Dr 542 = Cr 5125, refund Dr 5125 = Cr 542).
  - Company card: no advance and no 542 for the receipts, which are paid by the
    company: the receipt Dr 6xx/4426 = Cr 401 is settled Dr 401 = Cr 5125 of the
    card journal (supplier partner), matched with the card statement. Only the
    per diem is owed to the employee (Dr 625 = Cr 542, paid from the payment
    journal). The card journal can be set on the employee.
- The per diem entry falls back to today when the expense date is empty (the
  entry could not be created without a date).
- The migration (`migrations/20.0.3.6.0`) sets the Bank transfer mode on the
  existing reports whose payment journal is a bank or card journal. A report
  already in the Advance state keeps its posted advance (Dr 542 = Cr 5121,
  posted directly on the bank account as before); its difference is posted at
  validation on the outstanding account (5125) of the bank journal, which must
  then be set on its payment methods.

## 20.0.3.5.0 (2026-10-27)

- Expense reports in a foreign currency. The report currency follows the
  currency of the cash journal (it can be changed in draft) and the lines
  take it. Every journal entry (advance, receipts, settlement from 542, per
  diem, difference) carries the currency amount and its company currency
  value at the exchange rate of its own date (OMFP 1802/2014 pt. 319); the
  company currency balance left on 542 is closed as exchange difference on
  665/765. The journal items of the report show the currency amount. The
  migration (`migrations/20.0.3.5.0`) keeps existing reports in the company
  currency.

## 20.0.3.4.0 (2026-10-20)

- Port of 19.0.3.4.0 (a25d1caee). The line amount is now always the receipt
  total, VAT included, whatever the tax configuration. Before, with the
  standard Romanian purchase taxes (VAT on top of the price), VAT was added
  over the amount, so typing the receipt total inflated the expense, the
  deductible VAT and the amount owed to the employee. The migration
  (`migrations/20.0.3.4.0`) turns the amount of existing lines into their
  previous gross (base + VAT), so their base and VAT do not change; it is
  idempotent, so a database that already ran the 19.0.3.4.0 migration is not
  changed again.
- The cash entry that settles the advance difference (refund or extra
  payment) is dated on the expense date, not on the advance date.
- A direct supplier payment from the advance that no open bill covers is a
  supplier advance: the remainder is reclassified Dr 4092 = Cr 401 and
  reconciled, so no debit balance is left on 401.
- Tax columns and a "Vouchers" tab on the deduction form; the "Payments" tab
  is shown only when it has payments. Romanian labels fixed.
- Consultant sheet and screenshots updated; the screenshot test is back in
  this module and runs without `hr_expense`.

## 20.0.3.3.5 (2026-10-15)

- The number of per diem days now accepts one decimal (for example 2.5). For
  trips abroad the per diem is also paid for a part of a day (half up to 12
  hours), which a whole number could not hold. Existing values are kept; the
  column is converted on update.

## 20.0.3.3.4 (2026-10-10)

- **Fix (EXPENSES-001): the workflow and a done deduction are protected on the
  server.** The status could be changed by a direct write (for example over
  RPC) without the role checked by the Advance / Validate / Invalidate buttons,
  and the amounts and lines of a done deduction could still be changed after the
  receipts and journal entries were posted. The status is now changed only by
  the workflow buttons; on a done or cancelled deduction the advance, per diem,
  days, journals, accounts, dates, employee and lines can no longer be changed,
  and a correction is made by invalidating and validating again. A deduction is
  cancelled only by the accountant and only in Draft.
- In the Advance state, once the advance entry is posted, the advance amount,
  the cash and advance journals, the advance date, the employee and the company
  can no longer be changed (the settlement difference was computed against a
  different advance than the posted one: a fictitious refund and a credit
  balance on 542). Lines, days and per diem stay editable; to change the
  advance, invalidate the deduction.

## 20.0.3.3.3 (2026-10-07)

- Apps Store page in English (it was in Romanian), written from the 20.0 code, with
  Configuration and Usage sections, and the Romanian translation in its own tab
  (`readme/*.ro.md`). The test scenario is left out of the page. Summary in English; support
  address.

## 20.0.3.3.2 (2026-10-04)

- **Fix (EXPENSES-002): the expense lines are always in the company currency
  of the deduction.** A line could get another currency (the journal currency,
  the currency of the user's main company, or one sent by an integration such
  as the HR expense import), but its amount was still added to the totals and
  posted as company currency, so the currency shown on the line was wrong.
  The line currency is now derived from the deduction company and a currency
  sent on create/write is ignored; amounts are entered in the company
  currency. The migration (`migrations/20.0.3.3.2`) aligns the currency of
  existing lines; amounts, totals and posted entries do not change. Port of
  19.0.3.4.1 (dhongu/deltatech#3117). The 19.0.3.4.0 changes (gross line
  amount, settlement date, supplier advance 4092) are not part of this port.

## 20.0.3.3.1 (2026-10-01)

- Migration to Odoo 20.0: access rights and record rules moved to
  `security/ir.access.csv` (same roles and restrictions: own deductions for
  Employee, full access for Approver/Accountant, multi-company on deductions
  and lines); report uses `t-out`; journal entries unchanged from 19.0
  (covered by a full Dr/Cr scenario test).

## 19.0.3.4.0 (2026-10-01)

- The line amount is now always the receipt total, VAT included, whatever the
  tax configuration. Before, with the standard Romanian purchase taxes (VAT
  on top of the price), VAT was added over the amount, so typing the receipt
  total inflated the expense, the deductible VAT and the amount owed to the
  employee. The migration turns the amount of existing lines into their
  previous gross (base + VAT), so their base and VAT do not change.
- The cash entry that settles the advance difference (refund or extra
  payment) is dated on the expense date, not on the advance date.
- A direct supplier payment from the advance that no open bill covers is a
  supplier advance: the remainder is reclassified Dr 4092 = Cr 401 and
  reconciled, so no debit balance is left on 401.
- Tax columns and a "Vouchers" tab on the deduction form; the "Payments" tab
  is shown only when it has payments. Romanian labels fixed ("Alte
  informații", "Total chitanțe", "Diferență avans", "Cont diurnă", journals).
- Consultant sheet and screenshots updated; the screenshot test is back in
  this module and runs without `hr_expense`.

## 19.0.3.3.1 (2026-09-25)

- Fix: the "Expenses Deductions" smart button on the employee form had no
  group restriction, so any internal user without an expenses group got an
  access error on `deltatech.expenses.deduction` when opening an employee
  (e.g. a Time Off officer). The button is now shown only to the expenses
  groups (Employee, Approver, Accounting).
