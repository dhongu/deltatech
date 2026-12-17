1. Open **Manufacturing > Operations > Manufacturing Orders**, open a
   draft or confirmed order and click **Import Components**. The button
   is hidden once the production has started.

   ![Draft manufacturing order for 4.00 Units of Dulap arhivă, with an empty Components tab and the Import Components button highlighted](static/description/en/01_comanda_buton_import.png)

2. In the **Import Lines** wizard, select the **File** (XLSX, XLS, ODS,
   CSV or TXT), tick **Header Row** when the first row holds the column
   titles, choose **Match Product By** (Internal Reference, Barcode or
   Product Name) and click **Next**.

   ![Import Lines wizard, File step: the file lista_debitare.xlsx, Header Row ticked, Match Product By Internal Reference and the Next button highlighted](static/description/en/02_asistent_fisier.png)

3. Check **Import As** for each column: a product and a quantity column
   are required, the unit of measure is optional. Leave the other
   columns empty: a name column is recognised as **Description**, which a
   manufacturing order does not use, and the preview would stop with
   *This document does not use the targets: Description.* Click
   **Preview**.

   ![Columns step: Cod imported as Product, Denumire with an empty Import As, Cantitate as Quantity and U.M. as Unit of Measure](static/description/en/03_asistent_coloane.png)

4. Check the preview. The product to produce is **Not allowed**, a
   service is **Product not found** (only goods are matched) and an
   unknown, archived or unrelated unit is **Invalid unit of measure**.
   Fix the file and start again (**Cancel**, then **Import
   Components**), or tick **Skip Rows With Errors** and click **Import**.
   **Back** returns to the Columns step, where **Reload File** reads the
   same file again.

   ![Preview: PAL-18 24.00 Units, CANT-2 36.50 Units and BAL-01 2.00 Dozens OK; SRV-DEB Product not found and DA-03 Not allowed, in red; Rows with errors, imported only when skipped: 2](static/description/en/04_asistent_previzualizare.png)

5. The valid rows are added to the **Components** tab with the quantity
   and unit of the file.

   ![Components tab of the draft order: Placă PAL 18 mm 24.00 Units, Cant ABS 2 mm 36.50 Units and Balama aplicată 2.00 Dozens](static/description/en/05_componente_importate.png)

6. On a confirmed order, the imported components are confirmed at once
   and count in the component availability.

   ![Confirmed manufacturing order with the imported component Mâner aluminiu, 8.00 Units to consume, and Component Status Not Available](static/description/en/06_comanda_confirmata.png)

The units of measure are matched by their name in the language of the
user who imports the file.
