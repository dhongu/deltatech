## Viewing the Average Payment Period report

1. Open **Invoicing > Reporting > Average Payment Period** (with the Enterprise Accounting app:
   **Accounting > Reporting > Average Payment Period**). The pivot view opens grouped by **Partner**.
2. Keep customers and suppliers apart: click the **Total** row header, choose **Journal** under
   **Custom Group**, then expand each journal by **Partner**. The **Sales** journal gives the collection
   period of your customers, the **Purchases** journal the payment period towards your suppliers.
   For each row the pivot shows:
   - **Balance** — the reconciled invoice amount, tax included (positive for customers, negative
     for suppliers);
   - **Payment Days** — the effective collection (customers) or payment (suppliers) period,
     weighted by the invoice amount: `sum(amount × days) / sum(amount)`;
   - **Plain payment days** — the plain average of the days over the invoices, credit notes
     excluded. A customer who pays a large invoice in 10 days and a small one in 40 days shows
     about 13 weighted days and 25 plain days.

   ![Average Payment Period pivot grouped by Sales and Purchases journals and by partner: Alfa Construct 13 weighted Payment Days and 25.00 plain payment days, Sales 37 days, Purchases 40 days](static/description/en/01_pivot_parteneri.png)

3. Switch to the **Graph** view and pick **Payment Days** under **Measures** (the graph starts
   on **Count**) to compare partners at a glance.

   ![Bar graph of Payment Days by partner: Alfa Construct about 13 days, Beta Retail 75, Delta Materiale 45, Epsilon Logistic 20 and Gamma Design 30](static/description/en/02_grafic_parteneri.png)

4. Use the search bar to filter by partner, reference or date (the **Date** filter offers
   month, quarter and year), and the **Group By** menu to break the figures down by **Date**.

## How Payment Days are filled in

No manual action is needed. When an invoice line of a **Sales** or **Purchases** journal is fully
reconciled, the module stores the date of the counterpart line that closed it (the payment, or the
credit note) as **Payment Date**, and the number of days since the accounting date of the invoice as
**Payment Days**. Both are shown on the journal item form (**Review > Control > Journal Items**).

![Journal item form of a customer invoice receivable line: Date, Due Date 30 days later, Payment Date 10 days after the invoice and Payment Days 10](static/description/en/03_element_jurnal.png)

Only fully reconciled lines are counted: unpaid and partially paid invoices are left out. If a
reconciliation is undone, the line drops out of the report and its Payment Date and Payment Days
are cleared until the next full reconciliation.
