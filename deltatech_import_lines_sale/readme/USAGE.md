1. Go to **Sales → Orders → Quotations**, open the quotation of the customer and click **Import Lines**.
   The button is shown only on quotations (draft and sent); confirmed orders cannot receive imported lines.

   ![Quotation of the customer, still without lines, with the Import Lines button highlighted in the header](static/description/en/01_oferta_buton_import.png)

2. In the **File** step, select the file (XLSX, XLS, ODS, CSV or TXT), keep **Header Row** ticked when the
   first row holds the column titles, choose how products are found in **Match Product By** (**Internal
   Reference**, **Barcode** or **Product Name**) and click **Next**. A mapping saved for the customer is
   filled in **Saved Mapping** by itself.

   ![Import Lines wizard, File step: the customer file loaded, Match Product By set to Internal Reference and the Next button highlighted](static/description/en/02_asistent_fisier.png)

3. In the **Columns** step, check **Import As** for each column of the file. Columns with the usual titles
   (Code, Quantity, Unit Price, Discount, UoM, Name) are mapped by themselves. **Product** and **Quantity** are
   required. A name column is mapped on **Description**: clear its **Import As**, otherwise its text
   replaces the line description.
   Map **Unit Price** and **Discount (%)** only when the prices of the file must be used. Optionally fill
   **Mapping Name**, tick **Only For This Partner** and click **Save Mapping**, then click **Preview**.

   ![Columns step: the file columns mapped on Product, Quantity, Unit Price, Discount and Unit of Measure, the name column cleared, and the mapping saved only for this partner](static/description/en/03_asistent_coloane.png)

4. Check the preview. Rows with problems are shown in red with their **Status** and **Message**: a code
   that does not exist (or a product that cannot be sold) is **Product not found**, a unit of measure that
   is not related to the unit of the product is **Invalid unit of measure**. Tick **Skip Rows With Errors**
   and click **Import**, or close the wizard, fix the file and start **Import Lines** again: **Back** only
   returns to the **Columns** step and reads the same file.

   ![Preview: one row Product not found and one row Invalid unit of measure in red, the valid rows OK, Skip Rows With Errors and the Import button highlighted](static/description/en/04_asistent_previzualizare.png)

5. The valid rows become quotation lines, as if added by hand: the unit price comes from the pricelist of
   the customer and the taxes from the product, unless the file has a price or a discount mapped.

   ![Quotation with the imported lines: one line at the pricelist price and one line with the price and the discount from the file](static/description/en/05_oferta_linii_importate.png)

6. Saved mappings are listed in **Sales → Configuration → Import Line Mappings**. A mapping with a partner
   is proposed for the next quotations of that customer; a mapping without partner applies to all quotations.

   ![Saved mapping of the customer: document type Sales Order, the partner, the header and match options and the mapped columns](static/description/en/06_mapare_client.png)
