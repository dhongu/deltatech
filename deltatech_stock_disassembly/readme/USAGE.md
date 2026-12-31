Use a disassembly report to take one product out of stock and bring in the products that you get from it. Odoo
splits the cost of the product over the resulting products and posts one journal entry for the report.

**Step 1 — Create the report**

1. Go to **Inventory → Operations → Adjustments → Disassembly**. Click **New**.
2. In **Disassembled Product**, select the product. If the product has lots or serial numbers, select the lot or
   serial number.
3. Enter the **Quantity**. Make sure that the **Source Location** is correct.
4. Select the **Allocation Method**.

**Value** shows the estimated cost of the product. At validation, Odoo uses the actual cost of the stock: average
cost, FIFO layers or lot cost.

![Draft disassembly report: Disassembled Product Laptop service 15", Value 1,000.00 lei and Allocation Method Reference price highlighted](static/description/en/01_articol_dezmembrat.png)

**Step 2 — Add the resulting products**

1. In the **Results** tab, add one line for each product that you get.
2. Set **Type** to **Product** for a product that enters the stock. Recoverable waste that you keep in stock is also
   a **Product** line.
3. Set **Type** to **Loss** for a technological loss or non-recoverable waste. The line goes to the loss location.
4. Enter the **Quantity** and the **Unit** of each line. Change the **Destination** if necessary.
5. Fill in the column of the allocation method:
   - **Quantity**: nothing more; the quantities are converted to the unit of each product;
   - **Reference price**: the **Reference Price**; by default it is the product cost, in the unit of the line;
   - **Percentage**: the percentage of each line; the percentages must add up to 100;
   - **Fixed value**: the **Fixed Value** of each line; the last line gets the difference.

**Unit Cost** and **Value** show the allocation. Make sure that **Allocated** is equal to **Value**.

![Results tab: Placă de bază 500.00 lei, Modul memorie RAM 8 GB 300.00 lei, Deșeuri electronice 200.00 lei and a Loss line with 0.00 lei; the Reference Price column and Allocated 1,000.00 lei highlighted](static/description/en/02_rezultate_repartizare.png)

**Step 3 — Enter the committee and the reason**

1. Open the **Committee and Reason** tab.
2. Enter the **Reason**.
3. In **Committee**, enter one member on each line, as "name, position".

![Committee and Reason tab with the reason and three committee members](static/description/en/03_comisie_motiv.png)

**Step 4 — Validate the report**

Click **Validate**. Odoo then:

1. gives the report its number, **PVD/<year>/<number>**;
2. takes the product out of stock at its actual cost;
3. splits the cost over the lines and brings the resulting products into the stock at their values;
4. posts one journal entry for the report.

The rounding difference goes to the last line. You can disassemble only the own stock of the company.

![Validated report PVD/2026/00001 with the Stock Moves and Journal Entry buttons highlighted](static/description/en/04_proces_verbal_validat.png)

**Step 5 — Check the stock moves**

Click **Stock Moves**. Odoo shows the move of the disassembled product and one move for each line, with the number of
the report as the source document.

![Stock moves of report PVD/2026/00001, all in the Done state](static/description/en/05_miscari_stoc.png)

**Step 6 — Check the journal entry**

Click **Journal Entry**. The entry is in the stock journal, at the date of the report. Each line has the product.
Odoo does not net the lines that are on the same account.

![Journal entry of report PVD/2026/00001: 371000 to 371000 for the parts, 607000 and 346000 / 711000 for the residual products](static/description/en/06_nota_contabila.png)

**Step 7 — Print the report**

Click **Print**. The report shows the disassembled product, the resulting products, the losses, the totals and the
signatures of the committee. Odoo prints the report in the language of the company.

![Printed disassembly report PVD/2026/00001 with the tables, the totals and the signatures](static/description/en/07_proces_verbal_pdf.png)

**Losses above the norm**

A loss within the technological norm gets no value: its cost stays in the resulting products. For a loss above the
norm:

1. Select **Above Norm** on the **Loss** line.
2. Give the line a value: select **Fixed** and enter a **Fixed Value**, or use the **Percentage** method.

Odoo books the loss as an expense. After validation, Odoo posts a message about the non-deductible expense and the
input VAT adjustment.

**Fixed values**

Select **Fixed** on a line and enter a **Fixed Value** to keep this value with any method. Odoo deducts the fixed
values first and splits the rest over the other lines. You can use this for recoverable waste at its net realisable
value.

**Romanian chart of accounts**

For a company with the fiscal country Romania, Odoo selects the entry by the synthetic stock account:

- the same account (371 → 371): direct entry;
- own products used as materials or sold as goods, and materials sold as goods: direct entry;
- resulting products on 34x (for example 346): the product leaves through its expense account and the result enters
  through 711;
- goods to materials (371 → 30x) and materials of another kind (301 ↔ 302 ↔ 303): only if
  **Disassembly: reclassify goods and materials** is enabled in the Inventory settings;
- any other pair of accounts: Odoo refuses the validation before it moves the stock.
