1. Post the vendor bills as usual (**Invoicing → Vendors → Bills**). Only posted vendor bills with an accounting
   date in the last 12 months are used; drafts, cancelled bills and vendor credit notes are ignored.

   ![Vendor bills list with four posted bills, one of them older than 12 months](static/description/en/01_facturi_furnizor.png)

2. For each product line, the price is the line amount in the company currency (after discount, without taxes)
   divided by the quantity.

   ![Posted vendor bill with the Quantity and Price of the product line highlighted](static/description/en/02_factura_furnizor.png)

3. The scheduled action **Get purchase price history** recomputes the values every day for all products. To
   update them right away, activate the developer mode, go to **Settings → Technical → Automation → Scheduled
   Actions**, open the action and click **Run Manually**.

   ![Scheduled action Get purchase price history with the Run Manually button highlighted](static/description/en/03_actiune_programata.png)

4. Open the product (**Purchase → Products → Products**), tab **Purchase**: **Minimum purchase price**,
   **Maximum purchase price** and **Average purchase price** are shown under the vendor bills settings. In the
   example, the bills of the last 12 months have the prices 28, 30 and 32: minimum 28, maximum 32, average 30.
   The bill of 14 months ago, at 22, is not used.

   ![Product form, Purchase tab, with the minimum, maximum and average purchase prices highlighted](static/description/en/04_produs_preturi_achizitie.png)

Limits:

- The average is the simple average of the bill lines, not weighted by the quantity.
- The price is per unit of measure of the bill line: if a product is billed in different units (unit and box),
  the values mix them.
- The values are per product, not per variant: all the variants of a product are computed together.
- A product without vendor bills in the last 12 months keeps the last computed values.
- The Purchase tab of the product is shown only to the users of the Purchase app.
- Not recommended for multi-company databases: the bills of all companies are computed together.
