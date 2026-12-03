1. Create a customer invoice in the journal with *Delivery from invoice* and add the products.
2. Click **Confirm**. The sale order is created and confirmed, the delivery is validated and a note on the
   invoice links to the order.
3. When a product does not have enough stock, the invoice stays in draft and the message shows the available
   and the requested quantity.
4. To take goods back on the same invoice, add the product with a negative quantity: a return is validated
   together with the delivery.

The delivery is generated whichever way the invoice is posted: the **Confirm** button, the native batch
validation from the invoice list or its confirmation wizard. An invoice with a future invoice date is only
scheduled, so it is delivered when it is really posted.

![Journal with Delivery from invoice checked](static/description/en/01_jurnal_livrare_din_factura.png)
![Draft invoice with the Confirm button highlighted](static/description/en/02_factura_ciorna.png)
![Posted invoice with the note that links to the sale order](static/description/en/03_factura_confirmata.png)
![Sale order generated from the invoice, with delivered and invoiced lines](static/description/en/04_comanda_generata.png)
![Delivery validated for the sale order](static/description/en/05_livrare_validata.png)
![Journal items of the posted invoice](static/description/en/06_nota_contabila.png)
![Draft invoice with a negative quantity line for the return](static/description/en/07_linie_cu_retur.png)
![Sale order of the return invoice with the negative quantity](static/description/en/08_comanda_cu_retur.png)
![Journal items of the invoice with the return](static/description/en/09_nota_retur.png)
![Error message when the stock is not enough](static/description/en/10_stoc_insuficient.png)

With the standard Odoo 19 automatic valuation, the cost of the goods sold (607) is on the entry of the invoice, so
the sale (707) and the cost fall in the same period. With `l10n_ro_stock_account` and
`l10n_ro_stock_account_date` installed, the cost goes on the stock entry of the delivery, which takes the
accounting date of the invoice.

Limits:

- Use this journal only when the goods leave on the invoice date. Goods delivered earlier, especially in a
  previous month, are recorded at the delivery date (418) and invoiced afterwards, from the delivery.
- A negative line on the invoice must refer to the original invoice (number and date). The goods returned this way
  enter the stock at the current cost of the product, not at the cost of the original delivery: for an exact
  reversal of the cost, return them from the original delivery and issue a credit note.
