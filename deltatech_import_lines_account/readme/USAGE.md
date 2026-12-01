1. Open **Accounting > Accounting > Import from File** and choose the
   type: **Journal Entries**, **Invoices** or **Opening Balances**.
2. Select the file and the options:
   - **Journal** and **Date**: used for the rows without a Journal or Date
     column; required for the opening balance;
   - **Counterpart Account** (opening balance): receives the difference
     between the debit and the credit balances;
   - **Default Document Type** and **Payment Journal** (invoices);
   - **Post Documents**: on by default.

   ![Import from File wizard, File step: Journal Entries chosen among Journal Entries, Invoices and Opening Balances, the file note_contabile.xlsx, the Miscellaneous Operations journal and the Next and Download Template buttons](static/description/en/01_asistent_tipuri.png)

3. **Download Template** gives an XLSX with the expected column titles of
   the chosen type, recognised without manual mapping.

   ![Journal entries template: columns Number, Date, Journal, Account, Partner, Label, Debit, Credit, Analytic, Taxes and a two-row payroll entry](static/description/en/02_sablon_descarcat.png)

4. Click **Next**. The columns are recognised from their titles or from
   the saved mapping. Correct **Import As** where needed and, optionally,
   save the mapping.

   ![Columns step: nine columns recognised from their titles, each with its first value and its Import As target](static/description/en/03_asistent_coloane.png)

5. Click **Preview**. Nothing is written yet. Each row shows its
   document, its status, the column in error and the message. When one row
   of a document has an error, the other rows of that document are marked
   **Document Skipped**.

   ![Preview: 6 rows with errors and 2 documents ready; an unbalanced entry with the difference on the Debit column, account 4119 not found on the Account column, an entry in a locked period on the Date column and a row marked Document Skipped](static/description/en/04_previzualizare_erori.png)

6. Click **Import**. With errors, the import is refused with the list of
   errors (*Row 9, column Account: account 4119 not found*), unless **Skip
   Documents With Errors** is ticked. The created documents open in the Journal Entries list (or the
   Invoices / Bills list), filtered on them, each with the source file
   attached.

   ![Journal Entries list filtered on the imported documents: MISC/2026/11/0002 with reference NC-102 for 45.00 lei and MISC/2026/11/0001 with reference NC-101 for 1,210.00 lei, both posted](static/description/en/05_documente_importate.png)

## Columns

| Column | Journal entries | Invoices | Opening balances |
|---|---|---|---|
| Number | grouping key | invoice key (required) | – |
| Date | accounting date | accounting date | – (wizard date) |
| Journal | code or name | code or name | – (wizard journal) |
| Document Type | – | `out_invoice`, `in_invoice`, `out_refund`, `in_refund` (or Invoice, Vendor Bill, Credit Note…) | – |
| Invoice Date, Due Date | due date of the line | invoice date / due date | due date of the line |
| Partner | tax ID, reference or name | required | required on receivable and payable accounts |
| Account | code (required) | code (or Product) | code (required) |
| Debit / Credit / Amount | amounts (Amount = debit − credit) | – | balances |
| Currency | per line | currency of the invoice | per line |
| Amount in Currency | per line | – | per line |
| Product, Quantity, Unit Price, Discount | – | invoice line | – |
| Taxes | tax name or label | taxes of the line (empty = none) | – |
| Analytic | `CODE` or `CODE1:60;CODE2:40` | same | – |
| Payment Amount, Payment Date, Payment Journal | – | payment registered after posting | – |

## VAT lines in journal entries

Put the tax on the base line (expense or revenue account) and on the VAT
line (the account of the tax). The VAT line is recognised by its account;
both lines get the grid tags of the tax, so the amounts appear in the tax
report. Purchases or sales that must also appear in a partner listing of
invoices (in Romania, D394) are imported as invoices, not as journal
entries: documents issued as invoices are imported as invoices; journal
entries with VAT are meant for corrections and for operations without an
invoice coming from another program.

In the Taxes column write the tax name, its label on invoices or its
description. When the same name is used by a sales tax and a purchase tax
(e.g. *21% S* in the Romanian chart of accounts), a journal entry VAT line
chooses the tax by its account, and the base lines of the same entry take
the tax of that type, so a reversal (of a sale or of a purchase, on the
opposite side or as a negative amount) keeps its tax and gets the refund
grids. Only an entry without a VAT line decides by the side of the line
(debit = purchase, credit = sale); for a reversal there, write the tax
description. On invoices the document type decides.

![Posted journal entry NC-101, a technical example of the grids: line 628000 labelled Grile: bază with 1,000.00 and the 24 - TAX BASE grid, VAT deductible line 442600 with 210.00 and the 24 - VAT grid, vendor line 401100 with 1,210.00](static/description/en/06_nota_tva_grile.png)

## Accounts

The account is found by its code. A shorter code of the previous program
matches the code padded with zeros when only one account has it: in the
Romanian chart of accounts in Odoo (6-digit codes), *4111* matches 411100
and *5121* matches 512100. A code that exists neither way (e.g. *4119*)
gives *account 4119 not found*.

## Invoices with payment

Rows with the same Number make one invoice; the number goes to the
**Reference** and the **Payment Reference**, Odoo numbers the invoice. A
**Payment Amount** registers a payment after posting.

![Customer invoice F-1001 imported with two lines, total 2,178.00 and a payment of 1,000.00: Partial ribbon and amount due 1,178.00](static/description/en/07_factura_cu_plata.png)

## Opening balances

Choose **Opening Balances**, set the **Journal**, the **Date**, the
**Reference** and the **Counterpart Account**. One posted entry is created
at that date; a receivable or payable balance without partner is an error
on the Partner column.

![Import from File wizard on Opening Balances: date, reference Solduri inițiale and counterpart account 891000](static/description/en/08_asistent_solduri_initiale.png)

![Opening balance entry: bank, customer and vendor balances, share capital and one 891000 counterpart line with the difference](static/description/en/09_nota_solduri_initiale.png)

## Go-live: recommended order

1. Opening balances with counterpart 891. The receivable and payable
   accounts come either with their balance per partner or not at all, when
   they are followed per document through the open invoices of step 2;
   never both for the same partner. Account 891 must be of a balance sheet
   type: in the Romanian chart of accounts it comes as *Off-Balance Sheet*,
   and an entry cannot mix off-balance and balance sheet accounts (error on
   the Account column in the preview).
2. Open invoices with their remaining amount, as invoices on one line on
   account 891, without taxes, on a separate sales or purchase journal.
   Keep the original number, **Invoice Date** and **Due Date**, and set the
   **Date** (accounting date) to the opening balance date, so that the
   entry does not fall in an old, already declared or locked period. The
   invoices can then be reconciled with the future payments. Do not import the same receivable or payable
   balance both as a balance and as open invoices.
3. Check that account 891 has a zero balance.

For a go-live during the year, the year-to-date movements of the revenue
and expense accounts are loaded against 891 as a technical migration step
(expenses on debit, revenues on credit); 891 must end with a zero balance.
