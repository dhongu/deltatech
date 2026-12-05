1. Make sure the codes of the vendor are on the products: in **Purchase → Configuration → Vendor Pricelists**
   (or in the **Purchase** tab of the product), fill the **Vendor Product Code** on the line of the vendor.

   ![Vendor pricelist line of the product DA-03: the vendor and its Vendor Product Code F-7710 highlighted, the unit price 820.00](static/description/en/01_cod_produs_furnizor.png)

2. Go to **Purchase → Orders → Requests for Quotation**, open the request of the vendor and click
   **Import Lines**. The button is shown only on requests for quotation (draft and sent).

   ![Request for quotation of the vendor, still without lines, with the Import Lines button highlighted in the header](static/description/en/02_cerere_oferta_buton_import.png)

3. In the **File** step, select the vendor file and choose **Vendor Product Code** in **Match Product By**
   when the file holds the vendor codes, then click **Next**. The codes are looked up in the vendor
   pricelist of the order vendor (or of the contacts of its company), in the order company. This option is
   accepted only on requests for quotation.

   ![Import Lines wizard, File step: the vendor file loaded and Match Product By set to Vendor Product Code](static/description/en/03_asistent_cod_furnizor.png)

4. In the **Columns** step, set **Import As** on the columns that are not recognised by their title
   (**Product** and **Quantity** are required). A name column is mapped on **Description** by itself: clear
   its **Import As** to keep the standard line description. Map a price column on **Unit Price** only when the prices
   of the file must be used. Fill **Mapping Name**, tick **Only For This Partner** and click
   **Save Mapping** to have the columns and the match option proposed for the next files of the same
   vendor, then click **Preview**.

   ![Columns step: the code column mapped on Product, the quantity and price columns recognised, the name column cleared, and the mapping saved only for this partner](static/description/en/04_asistent_coloane.png)

5. Check the preview: a code of another vendor, or a product that cannot be purchased, is **Product not
   found**. Tick **Skip Rows With Errors** and click **Import**, or close the wizard, fix the file and start
   **Import Lines** again: **Back** only returns to the **Columns** step and reads the same file.

   ![Preview: the code of another vendor Product not found in red, the two codes of the vendor matched and OK, one with the price from the file](static/description/en/05_asistent_previzualizare.png)

6. The valid rows become order lines: the unit price comes from the vendor pricelist, as for a line added
   by hand, unless the row has a price in a column mapped on **Unit Price**; a **Discount (%)** column only
   sets the discount. The discount of the vendor pricelist line is not applied to imported lines: put it in
   the file when the vendor grants one.

   ![Request for quotation with the imported lines: one at the vendor pricelist price, one at the price from the file](static/description/en/06_cerere_oferta_linii_importate.png)

7. Saved mappings are listed in **Purchase → Configuration → Import Line Mappings**; the mapping keeps the
   vendor, the match option and the columns.

   ![Saved mapping of the vendor: document type Purchase Order, the vendor, Match Product By Vendor Product Code and the mapped columns](static/description/en/07_mapare_furnizor.png)
