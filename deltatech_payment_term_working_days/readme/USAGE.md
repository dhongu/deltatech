## Public holidays

The working days skip the weekends and the public holidays of the company:
the time off with no resource, entered for each year (see Configuration).

![Resource Time Off list with the 16 Romanian public holidays of 2026, from New Year to the second day of Christmas, with no resource and no working schedule](static/description/en/01_sarbatori_legale.png)

## Counting a payment term in working days

1. Go to **Accounting > Configuration > Payment Terms** and open or create a
   payment term.
2. On each line under **Due Terms**, choose **Count**:
   - `Calendar Days` — standard Odoo behaviour;
   - `Working Days` — the days after the invoice date (or after the end of the
     month) skip the weekends and the public holidays of the company.

   The count does not apply to the lines due "on the X of the next month",
   whose day is fixed.
3. Tick **Move to the Next Working Day** to move every due date that falls on
   a weekend or on a public holiday to the next working day.
4. Save. The new due dates apply to the invoices and bills created or reset to
   draft from now on; posted invoices keep their due dates.

![Payment term with a first line counted in Working Days, a second one in Calendar Days, Move to the Next Working Day ticked and the Preview for April 9, 2026 with the installments due on April 16 and May 11, 2026](static/description/en/02_termen_zile_lucratoare.png)

The **Preview** on the right shows the due dates computed with the company
calendar for the example date (today by default; April 9, 2026 in the screenshot).

## Examples

With a Monday-to-Friday schedule and the 2026 Romanian public holidays:

| Invoice date | Term | Due date |
|---|---|---|
| Friday 06.03.2026 | 3 working days | Wednesday 11.03.2026 |
| Thursday 09.04.2026 | 2 working days | Wednesday 15.04.2026 (Good Friday, Easter, Easter Monday skipped) |
| Thursday 30.04.2026 | 1 working day | Monday 04.05.2026 (1 May skipped) |
| Friday 06.03.2026 | 15 calendar days, moved | Monday 23.03.2026 instead of Saturday 21.03.2026 |

An invoice of Thursday 09.04.2026 with the term above: the first installment
(3 working days) skips Good Friday, Easter and Easter Monday and falls due on
16.04.2026; the second one (30 calendar days, Saturday 09.05.2026) moves to
Monday 11.05.2026. On the **Journal Items** tab of the invoice, show the
optional **Due Date** column: each receivable line carries the due date of its
installment.

![Invoice of April 9 on the Journal Items tab: the income on 704000, the VAT on 442700 and the two receivable lines of 605.00 lei, highlighted, due on Apr 16 and May 11](static/description/en/04_factura_scadente.png)

The printed invoice lists both installments with their due dates.

![Printed invoice, in the language of the Romanian customer, with the installments due on 16.04.2026 and 11.05.2026](static/description/en/05_factura_tiparita.png)

## Legal ceiling

When a line counted in working days may exceed 60 calendar days after the
invoice date, a warning is shown on the payment term. The overdue days, and the
late payment interest, are still counted in calendar days from the day after
the (moved) due date.

![Payment term of 45 working days with the yellow warning that a line counted in working days may exceed 60 calendar days after the invoice date](static/description/en/03_avertisment_plafon_legal.png)

## Working schedule without working days

If the working schedule of the company has no working time, or the public
holidays cover a whole year, the due date cannot be computed. An invoice with
such a payment term is not confirmed and a configuration error is shown. Correct
the working schedule or the public holidays, then confirm the invoice again. Odoo keeps the
days of the working schedule in its cache: if the due dates still follow the old
schedule, restart the server.

![Error shown when the invoice is confirmed: no working day could be found in a year for the company, check its working schedule and its public holidays](static/description/en/06_program_fara_zile_lucratoare.png)
