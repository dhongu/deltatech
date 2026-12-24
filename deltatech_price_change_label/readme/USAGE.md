1. Open the price change document from **Sales → Products → Product Price Change**. When the
   document has lines, the **Print Labels** button appears in its header.

   ![Price change document CLP000001 in the Done state, with the mug changed from 35.00 to 39.00 and the thermos from 79.00 to 89.00; the Print Labels button in the header is highlighted](static/description/en/01_document_buton_etichete.png)

2. Click **Print Labels**. The **Product Labels** wizard opens with one line for each product of
   the document, the warehouse of the document and the **Shelf label with price** layout. Leave
   **Price List** empty to print the current sales price (on an *In pricelist* document, see step 3); adjust **Label Qty** if needed, then
   click **Print**.

   ![Product Labels wizard: Warehouse Magazin Centru, Layout Shelf label with price, empty Price List, one line for the mug (39.00) and one for the thermos (89.00), each with Label Qty 1](static/description/en/02_asistent_etichete.png)

3. On a document of type **In pricelist**, the wizard proposes the **Price List** targeted by the
   document lines (or the document default pricelist), so the labels show the price confirmed in
   that pricelist instead of the general sales price. When the document lines target several
   pricelists, the **Price List** stays empty and becomes required: choose the pricelist to print,
   remove the lines of the products that are not in it, print, then open the wizard again for the
   other pricelist.

   ![Product Labels wizard opened from CLP000002, a document of type In pricelist: Price List Promoții magazin proposed and the thermos line at 79.00, the price confirmed in the pricelist](static/description/en/03_asistent_lista_preturi.png)

4. Each shelf label shows the product name, the price including taxes with the currency symbol,
   the internal reference (or barcode) and the unit of measure. The currency is the one of the
   selected price list, or the product currency when no price list is selected.

   ![Two shelf labels: the mug at 47.19 lei and the thermos at 107.69 lei, VAT included, with their internal references](static/description/en/04_etichete_raft.png)
