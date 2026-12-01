# Brief: deltatech_import_lines_account

## Request

01.12.2026: „Fă modulul `deltatech_import_lines_account`, preț 25 €, care importă din
Excel/CSV note contabile și facturi (clienți, furnizori, note de credit). Se construiește peste
framework-ul `deltatech_import_lines` [...] Peste concurent, pentru piața RO: solduri inițiale la
migrare și linii de TVA în notele contabile (cu grila de taxe corectă, ca să apară în
D300/D394).”

## Purpose

At every go-live and every month afterwards, accountants receive accounting data as
spreadsheets: the trial balance of the previous program, the open invoices, the payroll entry
from an external payroll program. Odoo's generic import needs one row per field and external
IDs, does not group lines into balanced entries and does not set the tax grids. With this module
the accountant loads journal entries, invoices and opening balances from an XLSX/CSV file, sees
every error by row and column before anything is written, and gets balanced, taxed documents.

## Who operates

The accountant (`account.group_account_user`, *Accounting / Accountant*). The saved column
mappings are managed by the accounting administrator (`account.group_account_manager`).

## Scope

- Suite and name: `deltatech` / `deltatech_import_lines_account` (the `deltatech_import_lines*`
  family is published on Apps from `deltatech`).
- New module, extension of `deltatech_import_lines` (file readers, number parsing, saved column
  mappings, same wizard steps: file → columns → preview → import).
- `depends`:
  - `deltatech_import_lines`: file readers, number parser, saved mappings;
  - `account`: journal entries, invoices, taxes, lock dates, payments.
  No Enterprise dependency: works on Community and Enterprise (tested on Enterprise).
- New models: `import.lines.account.wizard` (+ `.column`, `.row`, transient).
- Standard models extended: `import.lines.mapping` (three document types),
  `import.lines.mapping.column` (account column targets).
- Price: 25 EUR.

## Flow

1. *Accounting → Accounting → Import from File*: choose the type (Journal Entries, Invoices,
   Opening Balances), the file and the options (journal, date, counterpart account, post).
2. *Columns*: the columns are recognised from their titles or from the saved mapping; the
   accountant corrects them and can save the mapping.
3. *Preview* (dry run): every row with its document key, status, column and message; the
   number of documents, of valid rows and of rows with errors. Nothing is written.
4. *Import*: the documents are created (and posted if requested); the source file is attached
   to each document; the created documents open in a list.

## Acceptance criteria

- **CA1:** a file with two entries (same number/date/journal on their rows) → after Import, two
  journal entries exist with the rows grouped by key, the file attached to each.
- **CA2:** an entry whose debits ≠ credits → in Preview all its rows are in error with the
  difference in the message; Import is refused for it (not created even with *Skip Rows With
  Errors*: the whole document is skipped).
- **CA3:** a row dated in a locked period (fiscal year, tax or hard lock date) → error in Preview
  on the *Date* column; nothing written.
- **CA4:** the error message names the row and the column (*row 5, column Account: account 4111
  not found*).
- **CA5:** an entry with a base line (tax column) and a VAT line (VAT account of the tax) →
  after posting, the base line has the tax and the base grid tags, the VAT line has the tax
  repartition line and its grid tags; the amounts are those of the file (no recomputation).
- **CA6:** analytic distribution (`CODE` or `CODE1:60;CODE2:40`), partner, currency with amount
  in currency, and due date are written on the lines.
- **CA7:** an invoice file (customer invoice, vendor bill, customer and vendor credit notes) with
  header and lines on the same rows → one invoice per number, product by internal reference,
  account by code, taxes by name or code; totals as in the file.
- **CA8:** an invoice row with *Payment Amount* (and date, journal) → after import the invoice is
  posted and partially/fully paid with that amount.
- **CA9:** an opening balance file (account, partner, debit balance, credit balance) → one
  posted entry at the chosen date; the difference between the debit and credit totals goes to the
  configured counterpart account; without a counterpart account an unbalanced file is refused; a
  balance on a receivable or payable account without partner is an error on the *Partner* column.
- **CA10:** each type has a *Download Template* button giving an XLSX file with the expected
  column titles, which the wizard recognises without manual mapping.
- **CA11:** Preview does not write anything (no `account.move` created).

## Edge cases

- Multi-company: accounts, journals, taxes, partners and products are searched in the current
  company; the wizard works in `self.env.company`.
- A key with several dates or journals: the key is number + date + journal, so they are different
  documents (journal entries); for invoices the key is the number, and different partners or
  dates on the rows of one number are an error.
- Empty or total rows (no account and no amounts) are ignored.
- Ambiguous decimal comma (1,234) is refused, as in the framework.
- Import twice: documents are created again (no duplicate detection on the number) — the
  *Reference* is shown in the preview so the accountant can see it.
- Insufficient rights: menu and wizard only for `account.group_account_user`.

## Decisions taken

| Decision | Choice | Reason |
|---|---|---|
| Wizard | A dedicated wizard (not the line wizard of the framework) | The framework imports lines into one existing document, keyed by product; here one file creates many documents keyed by account. The file readers, number parser and saved mappings are reused. |
| Mapping storage | `import.lines.mapping` with three new document types | Same mapping screen and behaviour as the other extensions. |
| VAT lines | Amounts from the file; the module sets the tax, the repartition line and the grid tags, without recomputing | The source program already computed the VAT; recomputation creates rounding differences. |
| VAT line detection | A row with a tax whose account is the account of a tax repartition line of that tax is the VAT line; otherwise it is the base line | No extra column for the accountant. |
| Invoice number | Goes to *Reference* / *Payment Reference*; Odoo numbers the invoice | Keeps the Odoo sequence valid; the original number stays searchable. |
| Lock dates | Checked in Preview with Odoo's own lock date rules (fiscal year, sale/purchase by journal, tax when taxed, hard) | No date shifting: the accountant decides. |
| Unbalanced entry | Whole entry refused, never partially imported | An entry without some rows is worse than no entry. |
| Post | Option, on by default | Migration data is final; draft is available for checking. |
| Source file | Attached to every created document | Audit trail. |
| Opening counterpart | Any account chosen in the wizard; the documentation recommends 891 *Bilanț de deschidere* (OMFP 1802/2014, group 89), never 121 or 473 | Advice of the accounting expert (Pacioli): 891 is settled once all the opening batches are imported. |
| Partner on opening receivables/payables | Required on receivable and payable accounts | Partner ledgers, ageing and reconciliation need it (OMFP 1802/2014 pct. 329 alin. (1)). |
| D394 | VAT lines of journal entries reach the tax grids (D300) only; documents that must be in D394 are imported as invoices | D394 is built from invoices, not from journal entries. |
| Open invoices at go-live | The documentation recommends the remaining amount on one line on 891, without taxes; the payment columns stay available | Avoids doubling the revenue/VAT already in the opening balance and in declared periods. |
| Opening balance | One entry at the chosen date in the chosen journal; debit and credit balance columns netted per row | As the trial balance gives final balances. |

## Open decisions

None.

## Out of scope

- Bank statements (separate modules exist).
- Recomputing taxes from the base (the file gives the VAT).
- Duplicate detection by number between two imports (proposal for a next version).
- Reconciling the imported opening balances with the imported open invoices.
- Importing payments alone (without the invoice).
- AI reading of PDF balances (`deltatech_ai_trial_balance_import`).
