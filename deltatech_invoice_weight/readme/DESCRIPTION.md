Shows the total net and gross weight of the goods on sale orders, purchase orders
and invoices, and prints the weights on the invoice, for transport documents and
customer requests.

**Weights on documents.** Adds **Gross Weight** and **Net Weight** to sale orders
and purchase orders (in a new **Weight** tab) and to invoices and bills (in the
*Other Info* tab, after *Fiscal Position*). Invoices also get a **Package Weight**
field, filled in by hand.

**Calculated automatically.** The totals are recalculated whenever product
lines are added, removed or changed (product, quantity or unit of measure), as
long as the document can be edited. They are the sum over the product lines: the line quantity is converted to the product unit of measure and
multiplied by the product weight. The gross weight comes from the standard
**Weight** of the product and is converted to kg when weights are configured in
pounds. The net weight comes from the product net weight field
(`l10n_ro_net_weight`); this module does not show that field on the product form,
modules such as the Romanian stock localization do.

**Editable totals.** You can correct the weights by hand on the document. A
manual correction is kept until the lines change again; then the weights are
recalculated. Changing the weight on the product does not update existing
documents.

**Weight on the printed invoice.** When the invoice has a gross weight, the gross
and net weights are printed under the payment communication. Odoo prints that
communication only on customer invoices (and vendor refunds) with a payment
reference, so the weights do not appear on customer credit notes or vendor bills.

## Configuration

Set the **Weight** of each product on the product form, *Inventory* tab. The
weight unit (kilograms or pounds) is chosen in *Settings > General Settings*,
section *Units of Measure*.

## Limitations

- The weights are not available in *Accounting > Reporting > Invoice Analysis*
  or in the sales and purchase analysis reports.
- On the printed invoice the net weight is labelled "New weight".
