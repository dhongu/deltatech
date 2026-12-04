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
- **Rows with an ID:** when the file has the **External ID** column (`id`, from an import-compatible export) or `.id`, the row updates exactly that line. These lines are taken first.
- **Same product on several lines of the order:** a row without an ID looks among the lines with that product that no other row has taken. When only one is left, the row gets it; when several are left, the **Description** (`name`) column picks the line with the same description.
- **Rows that cannot be matched safely:** the import stops with an **error** on the **Product** column and changes nothing, instead of updating an arbitrary line. This happens when the product is on several lines and the row has no ID or description to pick one, when the file has more rows for a product than the order has lines with it, when the same line ID is on two rows, or when the row's ID is not a line of the order (a line deleted after the export, or a file from another order).
- **Skipped rows:** a product that is not found, or is not on an order that already has lines, cannot be loaded. These rows are listed as warnings on the import screen (`Product not found: ...`, `Product not on the order: ...`); review them after the import.
- **Order Reference column:** when the import does not start from the **Order lines** button, the order is read from the first row of the file; the column accepts the order number (for example `S00042`) or its database id.

3. After **Test**, read the yellow banner above the column mapping: it lists the rows that cannot be loaded (the screen may show only one of the warnings, so repeat **Test** after fixing the file).

   ![Import screen after Test: warning banner Product not found for the unknown product, above the column mapping](static/description/en/04_avertismente_import.png)

4. Open the lines again to check the result.

   ![Order lines after the import: quantities and prices taken from the file, the unmatched product skipped](static/description/en/05_comanda_dupa_import.png)
