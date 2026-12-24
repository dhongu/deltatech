1. Mark the product category of the pallets with **Pallet** (*Inventory > Configuration >
   Products > Product Categories*). The flag tells the invoice button which products are pallets;
   it does not trigger the pallet lines.

   ![Product category Pallets with the Pallet checkbox (1) enabled](static/description/en/01_categorie_palet.png)

2. On the product (*Sales > Products > Products*), tab **Inventory**, section **Palletizing**, set
   the **Pallet Product** and the **Pallet Qty Min** (the quantity that fills one pallet). The
   **Pallet Price** is computed: the pallet quantity at the sales price plus the price of the
   pallet (here 100 × 2.50 + 45.00 = 295.00), without taxes and pricelist.

   ![Product form, tab Inventory, section Palletizing: Pallet Product (1) EURO pallet, Pallet Qty Min (2) 100.00 and the computed Pallet Price (3) 295.00](static/description/en/02_produs_paletizare.png)

3. On a quotation (*Sales > Orders > Quotations*), add the product: the pallet line is added by
   itself with the number of full pallets. 250 bricks at 100 per pallet give 2 pallets (rounded
   down). The pallet line follows every quantity change and is removed with the last product that
   needs it; on a confirmed order it stays with quantity 0.

   ![Quotation lines: the solid brick with quantity 250.00 (1) and the EURO pallet with quantity 2.00 (2), total 715.00 lei](static/description/en/03_comanda_linie_palet.png)

4. On the customer invoice, click **Show pallets status**.

   ![Posted customer invoice with the solid brick and EURO pallet lines; the Show pallets status button (1) at the top](static/description/en/04_factura_buton_paleti.png)

5. The sales analysis opens as a pivot table with the pallets of the customer's confirmed orders
   (filtered on the customer company, so invoice and delivery addresses are included):
   quantity delivered, quantity invoiced and unit price.

   ![Sales Analysis pivot: EURO pallet at 45, Qty Delivered 3.00, Qty Invoiced 1.00, Unit Price 45.00 lei](static/description/en/05_situatie_paleti.png)

Pallets are counted on the summed quantity of the lines that share a pallet: two lines of 60 units
at 100 per pallet add one pallet. The
line quantity is not converted to the product unit of measure. Products without a **Pallet
Product** or a **Pallet Qty Min** are sold as usual.
