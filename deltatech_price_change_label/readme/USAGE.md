### Start a label store

1. Go to *Sales > Configuration > Label Stores* and create a store.
2. Set the *Price List* used at the cash register of the store. Leave it empty to print the sales price.
3. Set the *Locations* and the *Product Categories* to follow only a part of the products.
4. Set the *Label Language* and the *Label Layout*.
5. Click *Start: the Labels Are Correct* if the labels on the shelf are good. Click *Start: Print All
   Labels* if you do not know what is on the shelf.
6. Wait until the message about the check of the products disappears. Do not change prices until then.

![Running label store with the price list of the cash register and the number of labels to print](static/description/en/05_magazin_etichete.png)

If you change the locations, the categories, the price list, the language or the company of a running
store, all its products are checked again.

Click *Stop* to stop following the store. Its labels leave the *Labels to Print* list and the changes are
not recorded. When you start the store again, choose one of the two start buttons again.

### Print the labels in the queue

1. Go to *Sales > Products > Labels to Print*. The list shows the reason, the printed price and the new
   price of each label. A change comes in the list in a few minutes.

   ![Queue with the reason, the printed price and the new price of each label](static/description/en/06_etichete_de_tiparit.png)

2. Select the labels of one store and click *Print Labels*.
3. Check the lines and click *Print*. The labels are marked as printed.

   ![Product labels wizard opened from the queue, with the price list of the store](static/description/en/07_asistent_din_coada.png)

4. Replace the labels on the shelf. The labels are in the language of the store (Romanian in this example).

   ![Printed shelf labels with the prices including taxes](static/description/en/08_etichete_din_coada.png)

If you printed a label from the product or from a document, select it and click *Mark as Printed*. If a
label is lost or damaged, remove the *To Print* filter, select it and click *Print Again*. The label
is back in the queue: select it and click *Print Labels*.

### What is checked once a day

The cost, the exchange rates, the new stock in the locations of the store, the translations of the name
and the deposit are checked by the daily scheduled action. Click *Check Now* on the store to check them
immediately.

### Print the labels of a price change document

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
