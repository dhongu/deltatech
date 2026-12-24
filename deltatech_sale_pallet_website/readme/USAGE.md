1. On the product (*Website > eCommerce > Products > Products*), tab **Inventory**, section **Palletizing**,
   set the **Pallet Product** (the product that represents the pallet, sold at its own sales
   price) and the **Pallet Qty Min** (the quantity that fills one pallet). The **Pallet Price** is
   computed: the pallet quantity at the sales price plus the price of the pallet (here
   100 × 2.50 + 45.00 = 295.00).

   ![Product form, tab Inventory, section Palletizing: Pallet Product (1) EURO pallet, Pallet Qty Min (2) 100.00 and the computed Pallet Price (3) 295.00](static/description/en/01_produs_paletizare.png)

2. On the product page of the shop, at the bottom of the product details, the customer sees the price of a full
   pallet: *When buying 100 units, the price is 295.00 lei*.

   ![Shop product page of the solid brick: unit price 2.50 lei and, at the bottom of the product details, the line When buying 100 units, the price is 295.00 lei (1)](static/description/en/02_magazin_pret_palet.png)

3. When the product is added to the cart, the pallet line is added automatically with the number of
   full pallets: 250 bricks at 100 per pallet give 2 pallets (rounded down). The line is updated on
   every quantity change and removed with the last product that needs it; the delivery price and
   the cart quantity include the pallets.

   ![Order summary of the cart: the solid brick line (1) with quantity 250 and 625.00 lei, the EURO pallet line (2) with quantity 2 and 90.00 lei, total 715.00 lei](static/description/en/03_cos_linie_palet.png)

Products without a **Pallet Product** or a **Pallet Qty Min** are sold in the shop as usual. Pallets
are counted on the summed quantity of the cart lines that share a pallet: two lines of 60 units at
100 per pallet add one pallet.
