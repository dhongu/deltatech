Set the packaging materials on the product, in the **Packaging materials** section of
the **Inventory** tab. Each material takes two quantities per unit: **Purchase quantity**,
for the way the vendor packs the product, and **Sale quantity**, for the way it is
packed when shipped to the customer. Leave one of them at zero for a material used in
a single direction.

The same section exists on the product category, for the materials shared by a whole
range of products. A product that has no material of its own uses the ones of its
category; a category that has none uses the ones of its parent, so a configuration
set on a top category covers every subcategory under it. The materials of the product
take precedence over the ones of the category and replace all of them at once, and the
product form says that it uses the materials of its category as long as it has none
of its own.

![Packaging materials of a product category: paper and PET, with a purchase and a sale quantity](static/description/en/01_categorie_materiale.png)

![Packaging materials of a product, in the Inventory tab](static/description/en/02_produs_materiale.png)

The quantities have no unit of measure. Choose one unit for the whole company, such as
the kilogram, and use it on every product.

An empty configuration means *take the materials of the category*, so a product that uses no packaging material at all inside a category that does has to say so: tick **No packaging material** on the product. The option only stops the inheritance — a product that has materials of its own keeps using them.

Nothing is copied on the product: the materials are resolved when the quantities are
computed, so products created by hand, imported or coming from the website all follow
their category, and a change made on a category applies at once to its products.

On a customer or vendor invoice, the **Packaging materials** tab shows the quantity of
each material, computed as the invoiced quantity converted to the unit of
the product and multiplied by the configured quantity — the purchase quantity on vendor bills and refunds, the sale quantity
on customer invoices and credit notes. Materials with a zero quantity in that direction
are not reported. The quantities are computed again when the invoice is posted.

![Packaging materials tab of a customer invoice, with the Refresh button and the computed quantities](static/description/en/03_factura_client.png)

![Packaging materials tab of a vendor bill, computed with the purchase quantities](static/description/en/04_factura_furnizor.png)

To correct a quantity, edit it — or delete the line — directly in the tab. The
**Auto-update packaging materials** switch (shown without a label, on the right of the tab) is unset automatically, and the
validation of the invoice no longer overwrites what you entered. Press **Refresh** to
discard the corrections, compute the quantities from the invoice lines again and put
the invoice back under automatic update. Press it also on a duplicate or a credit note
created from a corrected invoice: its tab is empty and its automatic update is off.

To obtain the aggregate report, select several invoices in the list view, choose
**Actions > Packaging materials report** and click **Apply**. The report adds up all the
selected documents: credit notes are added, not subtracted, and draft invoices are
included. Run it separately for sales, purchases and credit notes. It also
computes and saves the quantities of the invoices under automatic update whose tab is
empty, so the user needs write access on them.

![Packaging materials report with the totals of the two selected invoices](static/description/en/05_raport.png)
