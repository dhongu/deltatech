Before you start, check the *Configuration* section: types are defined once, then offered on
sales orders, purchase orders and invoices. A type is a classification, a source of default values
and (for sales) stock routes. It has no direct accounting effect.

**Step 1 — Define an order type**

Go to **Sales → Configuration → Order Types** and click **New**. Fill in **Name** (for example
"Wholesale sale"), keep **Model** = *Sales Order* (it is filled in automatically when you open
the list from this menu), and optionally set **Allowed Users**, **Routes** and **Company**.
Empty **Allowed Users** means the type is available to everyone; the list filters the types
offered on sales orders only and is not a security rule. Empty **Company** means all companies.

Do not change **Model** after creation: the default values are tied to fields of the chosen
model. For another document, create a new type.

![Order type form Vânzare en-gros: Name and Allowed Users (empty, so available to everyone) highlighted, Model Sales Order, route Livrare directă and two default values](static/description/en/01_tip_vanzare_formular.png)

**Step 2 — Add default values**

On the **Default Values** tab add one line per field to pre-fill: choose the **Field** (for
example *Customer Reference* or *Payment Terms*) and fill in **Field Value**:

- text and selection values go **between apostrophes**, for example `'Wholesale order'`;
- booleans are `True` or `False`;
- numbers are written without apostrophes, for example `5`;
- relational fields (customer, payment terms, warehouse, journal) are picked in the **Related** column.
  Odoo pre-fills the first record found, so check it and change it if needed.

The **Field Type** column is filled in automatically for relational, char, selection, integer
and boolean fields. For float, monetary, date, datetime and long text fields, check it manually
(for example `12.5` or `'2026-12-31'`). Many2many and one2many fields cannot be used.

![Default Values tab: Customer Reference with Field Value 'Comandă en-gros', Payment Terms with Related 30 zile; the Related and Field Value columns are highlighted](static/description/en/02_valori_implicite.png)

Purchase types are defined in **Purchase → Configuration → Order Types**, and invoice types in
**Invoicing → Configuration → Invoicing → Invoice Types** (**Accounting** when Accounting is installed). The screen is the same; only the
target document differs.

![Order Types list in Sales: Vânzare en-gros, Vânzare retail and Vânzare Cluj, all on Sales Order](static/description/en/03_lista_tipuri.png)

**Step 3 — Pick the type on a sales order**

Go to **Sales → Orders → Quotations → New**. The **Order Type** field appears before the
customer and offers only the types you are allowed to use. When you pick one, its default values
are applied to the order. Default values apply at selection time; on draft or sent quotations they
are re-applied when Odoo recomputes them (see below). The field becomes read-only after confirmation or cancellation.

The **Journal** (invoice journal) is also visible on the order, in **Other Info → Invoicing**.

![Quotation S00001 with Order Type Vânzare en-gros highlighted; Payment Terms 30 zile comes from the type](static/description/en/04_comanda_vanzare_tip.png)

**Type values are kept on quotations.** On a draft or sent quotation with a type, a later change
no longer overwrites the fields set by the type. Before version 20.0.1.1.18, choosing the customer
after the type recomputed the **Salesperson** (from the customer), and from it the **Sales Team** and the
**Warehouse** (the salesperson's default warehouse): the order kept the other values of the type
(e.g. the journal) but was delivered from another warehouse. Now the type has the last word for the
fields in its default values that Odoo would recompute; fields the type does not set are recomputed as usual. Confirmed orders are not
touched. A value changed by hand on a typed quotation goes back to the type's value if a later
change recomputes it. The current values of the type are used, so open quotations pick up a change
of the type at the next recompute. When quotations with a type are imported or created by another
application, only the fields Odoo computes itself (salesperson, team, warehouse, payment terms,
pricelist) take the type's values; the other default values apply when the type is picked in the form.

![Quotation S00002 with Order Type Vânzare Cluj chosen before the customer Client București SRL; in Other Info, Salesperson Ioana Pop, Sales Team Vânzări Cluj and Warehouse Depozit Cluj come from the type and are highlighted](static/description/en/05_oferta_tip_apoi_client.png)

**Step 4 — Confirm the order**

Click **Confirm**. If types exist for sales and the order has none, users without the exception
right get the message *"You do not have the rights to confirm an order without specifying an
Order Type."* Orders from the website are not blocked. Quotations accepted or paid by the customer
in the portal are confirmed normally and stay without a type, so pick the type on the quotation
before sending it if you need it for reporting.

When the order lines have no route of their own, procurement uses the **routes of the type**;
the effect shows on the generated transfers.

![Quotation without a type opened by a salesperson: after Confirm, the Invalid Operation dialog says they cannot confirm an order without an Order Type](static/description/en/06_blocare_confirmare.png)

**Step 5 — Pick the type on a purchase order**

Go to **Purchase → Orders → Requests for Quotation → New**. **Order Type** appears before the
vendor, and **Journal** in **Other Info**, after **Fiscal Position**. The list of types is not
filtered by allowed users. The type can be changed only while the order is a draft. Confirmation
follows the same rule as for sales, without the website exception.

Set **Journal** manually or through a default value of the type. When you click **Create Bill**,
the vendor bill is issued in the order's journal and follows its sequence. If **Journal** is
empty, the default purchase journal is used.

![Purchase order P00001 with Order Type Achiziție marfă and, in Other Info, Journal Achiziții marfă, both highlighted](static/description/en/07_comanda_achizitie_tip.png)

![Draft vendor bill AMF/2026/12/0001 created from P00001, with Journal Achiziții marfă highlighted; the line is on account 607000 with 21% VAT](static/description/en/08_factura_furnizor_jurnal.png)

**Step 6 — Pick the type on an invoice**

Go to **Invoicing → Customers → Invoices → New**. **Invoice Type** is in **Other Info**,
**Invoice** group, after **Sales Team**, and is editable only in draft. The type is optional on
invoices: posting does not check it. It exists only on customer invoices and credit notes, and it is
not copied from the sales order, so choose it on the invoice. Its default values apply when picked.

![Draft customer invoice; in Other Info, Invoice group, Invoice Type Factură servicii highlighted](static/description/en/09_factura_tip.png)

**Step 7 — Filter, group and analyze**

The **Order Type** column is available (optional) in the lists of sales orders, purchase orders
and invoices. In search you get an **Order Type** field and an **Order Type** group-by. Sales and
purchase reports expose the type as a dimension through **Custom Group**.

![Sales Orders list grouped by Order Type, groups unfolded: Vânzare en-gros with S00003 of 2,420.00 lei and Vânzare retail with S00004 of 242.00 lei](static/description/en/10_grupare_pe_tip.png)
