## Export the order lines

1. Open a sales order and click the **Order lines** button at the top of the form.

   ![Sales order form with three lines; the Order lines button at the top is highlighted](static/description/en/01_comanda_buton.png)

2. The lines of the order open in a list with Order Reference, Product, Quantity and Unit Price. Select the lines and use **Actions → Export** to download them as an Excel file.

   ![Sale Order Lines list of the order with its three lines](static/description/en/02_linii_comanda.png)

## Import a file into the order

1. In the same list, open the gear menu next to the title and choose **Import records**.
2. Click **Load Data File**, map the columns, check the file with **Test** and click **Import**.

   ![Import screen with the Load Data File and Cancel buttons and the drop zone](static/description/en/03_import.png)

How the rows are matched:

- **Order without lines:** every row becomes a new line.
- **Order with lines:** every row updates the existing line with the same product. The product is recognized by the internal reference in square brackets (`[CODE] Name`, as in the export) or, failing that, by its exact name.
- **Same product on two lines of the order:** the first line is updated, with no error.
- **Same product several times in the file:** all rows target the same line, so the values of the last row are kept.
- **Skipped rows:** a product that is not found, or is not on an order that already has lines, cannot be loaded. These rows are listed as warnings on the import screen (`Product not found: ...`, `Product not on the order: ...`); review them after the import.
- **Order Reference column:** when the import does not start from the **Order lines** button, the order is read from the first row of the file; the column accepts the order number (for example `S00042`) or its database id.

3. After **Test**, read the yellow banner above the column mapping: it lists the rows that cannot be loaded (the screen may show only one of the warnings, so repeat **Test** after fixing the file).

   ![Import screen after Test: warning banner Product not found for the unknown product, above the column mapping](static/description/en/04_avertismente_import.png)

4. Open the lines again to check the result.

   ![Order lines after the import: quantities and prices taken from the file, the unmatched product skipped](static/description/en/05_comanda_dupa_import.png)
