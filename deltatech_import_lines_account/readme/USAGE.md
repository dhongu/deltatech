1. Open **Accounting > Accounting > Import from File** and choose the
   type: **Journal Entries**, **Invoices** or **Opening Balances**.
   **Download Template** gives an XLSX with the expected columns.
2. Select the file and the options:
   - **Journal** and **Date**: used for the rows without a Journal or Date
     column; required for the opening balance;
   - **Counterpart Account** (opening balance): receives the difference
     between the debit and the credit balances;
   - **Default Document Type** and **Payment Journal** (invoices);
   - **Post Documents**: on by default.
3. Click **Next**. The columns are recognised from their titles or from
   the saved mapping. Correct **Import As** where needed and, optionally,
   save the mapping.
4. Click **Preview**. Nothing is written yet. Each row shows its
   document, its status, the column in error and the message. When one row
   of a document has an error, the other rows of that document are marked
   **Document Skipped**.
5. Click **Import**. With errors, the import is refused with the list of
   errors (*Row 5, column Account: account 4111 not found*), unless **Skip
   Documents With Errors** is ticked. The created documents open in a list,
   each with the source file attached.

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
| Currency, Amount in Currency | per line | per invoice | per line |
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
entries.

## Go-live: recommended order

1. Opening balances without the receivable and payable accounts kept per
   document, with counterpart 891.
2. Open invoices with their remaining amount, as invoices on one line on
   account 891, without taxes, on a separate journal: the original
   number, date and due date are kept and the invoices can be reconciled
   with the future payments. Do not import the same receivable or payable
   balance both as a balance and as open invoices.
3. Check that account 891 has a zero balance.

For a go-live during the year, the revenue and expense accounts are
imported with their net cumulative balance.
