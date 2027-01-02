## Record the vendor stock

1. Open the product, go to the **Purchase** tab and open the vendor line in the **Vendors** list
   (the list is shown when the Purchase app is installed).
2. Fill in **Quantity Available** with the stock reported by the vendor, in the unit of measure of
   the product. The field is also an optional column of the **Vendors** list.

The vendor stock of a product is the sum of these quantities over its vendor lines without a
company, of the company of the order and of its parent companies; a line set on a variant counts
only for that variant. Enter the quantity in the unit of measure of the product, even when the vendor
line has another unit.

![Vendor line form of Electro Distribuție SRL: Vendor Product Code C16-1P, Quantity 10.00, Unit Price 14.50 RON and the Quantity Available field, 200.00, highlighted](static/description/en/01_furnizor_cantitate_disponibila.png)

## Choose the colours of the availability icon

Open **Sales → Configuration → Settings**, section **Quotations & Orders**, and pick a colour for
each case: stock will be fulfilled (green), fulfilled but no free quantity today (cyan), not
fulfilled (red), vendor quantity available (yellow).

![Sales settings, Quotations & Orders section: the four colours of the icon, highlighted and numbered, each with its label](static/description/en/02_setari_culori.png)

## Read the availability on the sales order

On a quotation, the chart icon next to the quantity of each line is coloured:

- **green**: the demand will be fulfilled and there is free stock today;
- **cyan**: the demand will be fulfilled by planned receipts, but there is no free stock today;
- **red**: the demand will not be fulfilled and the vendor has no stock;
- **yellow**: the demand will not be fulfilled from the warehouse of the order, but the vendor has stock.

The optional columns **Vendor Quantity Available** (vendor stock in the unit of measure of the line)
and **Stock/WH** (free stock per warehouse, when the company has more than one warehouse) can be
shown from the optional columns menu of the order lines.

![Quotation for Instal Construct SRL in RON with four lines: green availability icon on Cablu, cyan on Priză, red on Tablou and yellow on Disjunctor; the highlighted Vendor Quantity Available column, header shortened, shows 200.00 on Disjunctor and Stock/WH shows BUC 120 and CLJ 40 on Cablu, CLJ 30 on Disjunctor](static/description/en/03_comanda_iconite_colorate.png)

Click the icon to open the availability popover. Besides the standard forecast it shows:

- **Free Stock per Warehouse**: the free stock in each warehouse, the warehouse of the order first
  (badge **Order**, listed even without stock), the other warehouses only when they have stock;
- **Vendor Stock**: the stock reported by the vendor, when there is any.

![Availability popover of the Disjunctor C16 1P line: BUC with the Order badge and 0 in red, CLJ with 30 in green, and the Vendor Stock row with 200](static/description/en/04_popover_stoc_furnizor_depozite.png)

Click a warehouse code to open the forecast report of the product in that warehouse.

![Forecasted report of Disjunctor C16 1P filtered on Warehouse: Depozit Cluj: 30.00 on hand, no incoming or outgoing, 30.00 Units forecasted; below, Free Stock 30.00 Units](static/description/en/05_prognoza_depozit.png)
