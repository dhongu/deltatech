Set the **Weight** of each product on the product form, *Inventory* tab, *Logistics* group. The net weight comes
from the product net weight field shown by the Romanian stock localization or by Document Weight.

**Sales orders.** Open the **Weight** tab of a quotation or sales order: **Gross Weight** and **Net Weight** show the
total over the product lines. For example, 10 bags of tile adhesive (25.5 kg gross, 25 kg net) and 4 units of grout
(5.2 kg gross, 5 kg net) give 275.80 kg and 270.00 kg.

![Quotation S00001, Weight tab: Gross Weight 275.80 and Net Weight 270.00, both highlighted](static/description/en/01_comanda_vanzare_greutate.png)

**Automatic update.** When you change the quantity, the product or the unit of measure of a line, or add or remove a
line, the weights are updated in the form right away and kept on save. With 20 bags of adhesive, they become
530.80 kg and 520.00 kg.

![Quotation S00002 after the adhesive quantity was changed to 20, Weight tab: Gross Weight 530.80 and Net Weight 520.00](static/description/en/02_comanda_vanzare_recalculata.png)

**Manual correction.** You can type another value in the weight fields. It is kept until the lines change again.
Changing the weight on the product does not update existing documents.

![Quotation S00003, Weight tab: Gross Weight corrected by hand to 340.00 and highlighted, Net Weight still 270.00](static/description/en/03_corectie_manuala.png)

**Purchase orders.** The **Weight** tab of a request for quotation or purchase order has the same fields, calculated
the same way.

![Request for quotation P00001, Weight tab: Gross Weight 1,124.00 and Net Weight 1,100.00](static/description/en/04_comanda_achizitie_greutate.png)

**Invoices and bills.** In the *Other Info* tab, after *Fiscal Position*, the invoice shows **Gross Weight**,
**Net Weight** and **Package Weight**. The first two are calculated from the invoice lines; the package weight is
filled in by hand.

![Customer invoice INV/2026/00001, Other Info tab: Gross Weight 275.80, Net Weight 270.00 and Package Weight 0.00 under Fiscal Position](static/description/en/05_factura_alte_informatii.png)

**Printed invoice.** When a customer invoice has a gross weight, the gross and net weights are printed under the payment
communication. They do not appear on customer credit notes, vendor bills or invoices without a payment reference.

![Printed invoice INV/2026/00001: Gross weight 275.80 and New weight 270.00 under the payment communication](static/description/en/06_factura_pdf.png)
