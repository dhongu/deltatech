## Generating the forecast

1. Go to **Invoicing > Reporting > Payment forecast > Generate payment forecast**
   (**Accounting > Reporting > ...** with the Enterprise Accounting app).
2. In **Payment Forecast Wizard**, set the **End Date** (the forecast horizon) and the
   **Company**, then press **Compute forecast**. The report opens on the lines of this run.

![Payment Forecast Wizard with the End Date and the Company, and the Compute forecast button](static/description/en/01_generare_forecast.png)

For each posted, unpaid or partly paid invoice, vendor bill or credit note due by the end date,
the module takes the partner's average payment delay (accounting date to payment date, weighted by
amount, on its fully reconciled invoices of the last 365 days). If the accounting date plus that delay falls
after the end date, the **Payment amount** is 0; otherwise it is the open amount. A partner without payment
history counts in full. A new manual run replaces the previous *Custom* lines of the same company.

## Reading the report

1. Open **Invoicing > Reporting > Payment forecast > Payment forecast report**.
2. Group by **Days**: *Custom* is the manual run, the other groups are scheduled runs. Each row is
   an open invoice with its **Move Type** (*Customer receipts* or *Vendor payments*), date, due
   date, amount, open amount and **Payment amount**, in company currency; vendor bills and customer
   credit notes are negative. The lines are read-only: they are created by the forecast run.

![Payment Forecast Report grouped by Days, with the Custom group open and one line per open invoice](static/description/en/02_raport_lista.png)

3. Open a line, shown by its invoice number, to see the **Payment amount** next to the **Invoice
   amount residual**. Below, the customer
   usually pays in 75 days, so nothing is expected by the end date.

![Forecast line of a slow-paying customer: Invoice amount residual 9,680.00 and Payment amount 0.00](static/description/en/03_detaliu_linie.png)

4. Switch to **Pivot**, choose the measures **Invoice amount residual** and **Payment amount**,
   rows **Move Type** and **Partner**, columns **Days**, to compare what is due with what is
   expected on each horizon. The **Total** column adds the horizons together; compare the horizon
   columns instead.

![Pivot of the open amount and the payment amount by move type, partner and horizon](static/description/en/04_pivot_prognoza.png)

5. Switch to **Graph** with the **Payment amount** measure, grouped by **Partner** and **Days**.

![Bar chart of the payment amount per partner for the Custom and 60-day horizons](static/description/en/05_grafic_prognoza.png)

## Scheduled forecast

The module installs the scheduled action **Payment forecast: 60 days**, which runs daily and
replaces, for each company, the lines whose **Days** is 60. For another horizon, edit its code in
**Settings > Technical > Automation > Scheduled Actions** (`model.get_forecast_cron(60)`, 60 = horizon
in days) or duplicate it.

## Limits

- The delay is counted from the invoice accounting date, not from the due date. A payment
  expected after the end date gives 0; it is not moved to a later period, and invoices due after the end date are
  left out.
- The payment history uses the receivable and payable accounts of the invoices; partners whose
  invoices are not reconciled with their payments count in full.
- Amounts are in company currency at the invoice rate. Unreconciled down payments do not reduce
  the open amount.
