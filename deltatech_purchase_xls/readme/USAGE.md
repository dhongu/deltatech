### Import lines from Excel

1. Prepare the `.xlsx` file on its first sheet. The default columns are, in
   order: vendor code, internal code, name, quantity, price, unit of measure
   (the format produced by the export). A row needs a vendor code or an
   internal code; rows without any code are skipped.

   ![Vendor Excel file with the columns Vendor code, Internal code, Name, Qty, Price and UoM; the last row has only the internal code BAL-35](static/description/en/01_fisier_excel.png)

2. Open a request for quotation in the *RFQ* state and choose
   **Import Purchase Line** from the Actions menu (⋮ next to the order number).

   ![Request for quotation in the RFQ state with the Actions menu open and Import Purchase Line highlighted](static/description/en/02_cerere_oferta_actiuni.png)

3. In the wizard, select the **File**, keep or adjust **Fields** (the column
   order of the file), tick **Header row** if the first row holds titles, and
   choose the options: **Create missing product**, **Is amount** (the price
   column holds the line amount) and **Search by internal code**. Click
   **Apply**.

   ![Import Purchase Line wizard with the file loaded, the default Fields, Header row ticked and the Apply button highlighted](static/description/en/03_fereastra_import.png)

4. The lines are added to the **Products** tab. Rows without a vendor code are
   found by the internal code column. An empty or text quantity, a zero
   quantity with an amount, or an empty file stop the import with a message.

   ![Products tab of the request for quotation with the three imported lines, their quantities, unit prices and 21% VAT](static/description/en/04_linii_importate.png)

### Export lines to Excel

5. On one or more purchase orders, open the **Print** menu and choose
   **Export Purchase Lines**, then click **Apply** and download
   `purchase_order.xlsx`. The file can be imported back with the default
   fields, including the products without a vendor code.

   ![Export Purchase Line wizard in the Export Complete state with the purchase_order.xlsx download link](static/description/en/05_export_complet.png)

   ![Exported file with the columns Code, Internal Code, Name, Qty, Price and Unit of Measure; the product without a vendor code has an empty Code](static/description/en/06_fisier_exportat.png)

### Update existing lines

6. The **Order lines** smart button opens the list of the order lines. Use
   **Import** from the ⋮ menu of the list: each row is matched by product to a
   line of the order (in order when the same product is on several lines), and
   rows whose product is not on the order are dropped. Opened without an order,
   the import takes the order from the order column of the file when all rows
   point to the same order.

   ![Purchase Order Lines list of the order with the ⋮ menu open and Import highlighted](static/description/en/07_lista_linii_comanda.png)
