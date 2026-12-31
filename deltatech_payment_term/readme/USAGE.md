## Generating the installments of a payment term

1. Go to **Invoicing > Configuration > Payment Terms** (or **Accounting > Configuration > Payment
   Terms**), open a payment term or create a new one with just its name, and click **Create Rate** in
   the form header.

   ![Payment term form with its default single line (100% Percent, 0 days after invoice date) and the Create Rate button highlighted](static/description/en/01_termen_plata_generare_rate.png)

2. The **Payment Term Rate Wizard** takes the name of the term. Fill in:
   - **Type** — `Percent` (advance and rates as a percentage of the invoice total) or `Fixed Amount`
     (advance and rates as amounts in the invoice currency);
   - **Day of the Month** — the day each rate falls due (e.g. `15`); days 29–31 fall on the last day
     of shorter months;
   - **Number of rates** — how many rates follow the advance; it starts from the current number of
     lines minus one, so it is 0 on a new term;
   - **Advance** — percentage (0–100) or amount due on the invoice date;
   - **Rate Value** — amount of each rate, shown only with `Fixed Amount`.

   Click **Apply**. The existing lines of the term are replaced.

   ![Rate wizard filled with Type Percent, Day of the Month 15, Number of rates 3, Advance 30 and the Apply button highlighted](static/description/en/02_asistent_rate.png)

3. The term now has the advance, due on the invoice date, and one line per rate, due on the selected
   day of each following month ("Days end of month on the" due type, moved by the **Extra Months**
   column added by the module). Rates are rounded down and the last line takes the remainder, so the
   lines always add up to 100%. Check the amounts and dates in the **Preview** before using the term.
   With `Fixed Amount`, the last rate is the remainder of the invoice, not the **Rate Value**.

   ![Generated payment term: a 30% advance on the invoice date and three 23.33% rates on the 15th with Extra Months 0, 1 and 2, and the Preview with the four due dates](static/description/en/03_termen_plata_rate_generate.png)

## Using the term on sale orders and invoices

4. Select the term in **Payment Terms** on a sale order (**Sales > Orders > Orders**). The **Sale in
   Rates** flag is set automatically when the term has more than one line; it is stored, so it can be
   used in filters and groupings. The term passes from the order to its invoice.

   ![Confirmed sale order with the generated payment term and the Sale in Rates flag highlighted](static/description/en/04_comanda_vanzare_in_rate.png)

5. On the customer invoice (**Invoicing > Customers > Invoices**), the **In Rates** flag shows the
   same thing, and the **Rates** smart button appears on customer invoices and credit notes.

   ![Posted customer invoice with the In Rates flag and the Rates smart button highlighted](static/description/en/05_factura_in_rate.png)

6. Click **Rates** to list the receivable lines of the invoice, one per rate, with their due date,
   amount and residual. The debit total is the invoice total; the residual of a rate drops as
   payments are reconciled with it.

   ![Rates of the invoice: four receivable lines, the advance due on the invoice date and three rates on the 15th of the following months, totalling the invoice amount](static/description/en/06_factura_lista_rate.png)

## Following the open rates of a customer

7. The **Rates** smart button is also on the partner form (**Invoicing > Customers > Customers**).

   ![Customer form with the Rates smart button highlighted](static/description/en/07_partener_buton_rate.png)

8. It lists the open (not reconciled) receivable due lines of the partner's posted invoices, whatever
   their payment term. Overdue rates show their due date in red; a fully paid rate leaves the list.

   ![Open rates of the customer from two invoices, with the overdue advance of last month's invoice and the total residual still to collect](static/description/en/08_partener_lista_rate.png)

## Running the wizard from a sale order or an invoice

The wizard is also in the **Actions** (gear) menu of sale orders and invoices. Started from there, it
creates a **new** payment term with the name entered in the wizard; the term is not set on the
document, so select it afterwards in its **Payment Terms** field. To change an existing term, start
from the payment term form.
