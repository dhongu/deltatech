1. Go to **Inventory > Configuration > Putaway Rules** and create a rule for each location, for a **Product** or a **Product Category**, with the location in **Store to**. The order of the rows is the picking priority: the first row is picked first. After creating the rules, drag them at least once into the wanted order; rules left with the same sequence are taken in the alphabetical order of their location.

   ![Putaway Rules list: a rule for the product Screw M6 x 20 to Shelf A - fast access, then two rules for the category Warehouse consumables to Shelf B and to Mezzanine - reserve; the Store to column is highlighted](static/description/en/01_reguli_plasare.png)

2. Go to **Inventory > Configuration > Product Categories**, open the category and set **Force Removal Strategy** to **Priority**. You can also set **Removal Strategy: Priority** on the stock location; the strategy of the category takes precedence.

   ![Product category Warehouse consumables with Force Removal Strategy set to Priority](static/description/en/02_categorie_prioritate.png)

3. On the product form, click the **Quantity On Hand** value (a link visible to Inventory administrators) to open the stock per location. In the example the product has 10 boxes in each of Shelf A, Shelf B and Mezzanine; after the delivery below is reserved, the **Reserved Quantity** column shows 10 on Shelf A, 5 on Shelf B and none on the Mezzanine.

   ![Stock by Location list for Screw M6 x 20 (box of 100): 10.00 boxes in each of three internal locations, with the highlighted Reserved Quantity column showing 0.00, 5.00 and 10.00](static/description/en/03_stoc_pe_locatii.png)

4. Confirm a delivery and click **Check Availability**. Click **Details** on the product line: the **Detailed Operations** dialog shows the locations in priority order. For 15 boxes, 10 are picked from Shelf A (first rule) and 5 from Shelf B (second rule); the Mezzanine is not used.

   ![Delivery in state Ready with the Detailed Operations dialog: the Pick From column (highlighted) shows 10.00 boxes from WH/Stock/Shelf A - fast access and 5.00 from WH/Stock/Shelf B](static/description/en/04_livrare_rezervata.png)

A rule gives priority only to the exact location in **Store to** (not its sub-locations) and only to the product's own category. A delivery reserved before the rules changed keeps its locations: unreserve it and check availability again.
