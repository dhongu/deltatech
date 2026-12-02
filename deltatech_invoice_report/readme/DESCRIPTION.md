Extends the standard Odoo invoice analysis report and the product form with
purchase/sales history data, making it easy to see how much of each product
was bought or sold in any given year without leaving the product record.

**✨ Key features:**

- Adds **Region** (state of the invoiced partner) and **Default Supplier** (among
  the vendors of the product, the oldest partner record) to `account.invoice.report`, so the invoice
  analysis can be grouped by customer region or by product supplier.
- Adds a **History** tab on the product form showing yearly net quantities
  invoiced (qty in from vendor bills, qty out from customer invoices, credit
  notes subtracted, in the product unit of measure).
- A **Refresh** button on the History tab recomputes the history on demand for
  the current product using an optimised raw SQL query.
- A daily **cron job** (`Update Product Invoice History by Year`) keeps the
  history table up to date automatically across all products.
- An **Invoiced** smart button on both the product template and product variant
  form opens the Invoice Analysis report on the sales invoices and credit notes
  of that product, grouped by year and document type.
