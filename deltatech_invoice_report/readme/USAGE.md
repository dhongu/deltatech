## Viewing the invoiced history on a product

1. Open a product, for example from **Invoicing > Customers > Products** (or from
   **Sales**, **Purchase** or **Inventory**), and click the **History** tab.
2. The table shows one row per year, most recent first:
   - **Qty In**: quantities on vendor bills, minus vendor credit notes;
   - **Qty Out**: quantities on customer invoices, minus customer credit notes.

   Quantities are converted to the unit of measure of the product and include all
   its variants. The rows are read-only.
3. Next to **Refresh**, **Last computed:** shows when the history of the product
   was last rebuilt, by **Refresh** or by the scheduled action; invoices posted
   after that moment are not in the table yet. It is hidden until the first run.
4. Click **Refresh** under the table to rebuild the history of this product
   immediately from all posted invoices; otherwise the daily scheduled action
   refreshes it.

![Product form on the History tab: years 2026, 2025 and 2024 with Qty In 580, 500, 400 and Qty Out 590, 480, 350; the Invoiced smart button, the Refresh button under the table and the Last computed date next to it are highlighted](static/description/en/01_produs_istoric.png)

These are invoiced quantities, not stock quantities: they can differ from
receipts and deliveries (uninvoiced receipts, invoices issued before delivery).

## Opening the Invoice Analysis for a product

1. On the product form, click the **Invoiced** smart button (also available on
   the product variant form, where it shows only that variant).
2. The **Invoices Analysis** opens with the **Invoiced** filter (posted
   documents only) on the customer invoices and credit notes of the product,
   grouped by year. Switch to the **Pivot** view: the columns split
   **Customer Invoice** and **Customer Credit Note**, with **Product Quantity**
   and **Untaxed Amount**; credit notes are negative.

![Invoices Analysis pivot opened from the product, with the Invoiced filter: years 2024 to 2026 in rows, Customer Invoice and Customer Credit Note in columns; in 2026, 600 bags invoiced, -10 on the credit note, 590 net for 106,200.00 untaxed](static/description/en/02_analiza_produs.png)

## Grouping the Invoice Analysis by region

1. Go to **Invoicing > Reporting > Management > Invoice Analysis** and switch to
   the **Pivot** view.
2. The analysis opens with the **Invoiced** and **Customers** filters on and
   grouped by month: remove only the monthly grouping (keep **Customers**),
   then choose **Group By > Region**.
3. Each row is the state of the customer company (the commercial partner of
   the invoice); partners without a state are
   grouped under **None**.

![Invoices Analysis pivot with the Invoiced and Customers filters, grouped by Region: Cluj, Iași and Timiș in rows, product categories in columns, 472,390.00 untaxed in total](static/description/en/03_analiza_judet.png)

## Grouping the Invoice Analysis by default supplier

1. In the same analysis, choose **Group By > Custom Group > Default Supplier**.
2. Sales are split by the vendor set on the product. When a product has several
   vendors, the module takes the oldest partner record among them, not the
   order of the list and not the vendor of each actual purchase.

![Invoices Analysis pivot with the Invoiced and Customers filters, grouped by Default Supplier: Agro Furnizor SRL 252,890.00 and Semințe Vest SRL 219,500.00](static/description/en/04_analiza_furnizor.png)

## Automatic daily refresh

The scheduled action **Update Product Invoice History by Year** (**Settings >
Technical > Automation > Scheduled Actions**, in developer mode) runs once per
day and rebuilds the history of all products. Use **Run Manually** to build it
right after installation or after an invoice import. Each run also updates the
**Last computed** date on the History tab of every product.

![Scheduled action Update Product Invoice History by Year: model Product, executed every 1 day, active, with the Run Manually button highlighted](static/description/en/05_actiune_programata.png)
