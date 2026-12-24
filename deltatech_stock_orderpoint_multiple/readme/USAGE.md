1. Open **Inventory > Operations > Procurement > Replenishment**. Click the column selector at the right of
   the list header and tick **Multiple Quantity**. The menu requires the *Inventory / Administrator* role and
   opens with only the manual, not snoozed rules that have something to order; select **All** in the left panel
   and clear the search filters to see every rule.

   ![Replenishment list with the column selector open and the Multiple Quantity option highlighted](static/description/en/01_coloana_multiplu.png)

2. Type the multiple on the rule, for example 100 for boxes of 100 pieces. **To Order** shows 0.00 while the
   line is being edited. Click **Save**.

   ![Rule being edited, with 100.00 in the Multiple Quantity column](static/description/en/02_multiplu_completat.png)

3. **To Order** is recomputed as soon as the line is saved:

   - with a maximum quantity, it is rounded down (1,138 becomes 1,100);
   - without a maximum quantity (min and max are both 0), it is rounded up (38 becomes 100);
   - when less than one multiple is needed, one full multiple is ordered (6 becomes 10);
   - with a multiple of 0, the standard Odoo quantity is kept.

   ![Replenishment list with the rounded quantities in the To Order column](static/description/en/03_cantitati_rotunjite.png)

4. A negative multiple is refused when the line is saved.

   ![Validation error: Multiple Quantity must be greater than or equal to zero](static/description/en/04_valoare_negativa.png)

5. Click **Order**. For a purchased product, the request for quotation gets the rounded quantity. Rules with the
   automatic trigger use the same quantity when the scheduler runs.

   ![Request for quotation with a quantity of 1,100.00](static/description/en/05_cerere_oferta.png)

A quantity typed directly in **To Order** is kept as typed, without rounding, even if the multiple is changed
afterwards, until it is reset with the undo arrow on the line or the order is launched.
