**Step 1 — Set the trade markup on the product**

Go to **Sales → Products → Products** and open the product. If the Sales app is not installed, use
**Invoicing → Customers → Products**. In the **General Information** tab, the **Trade Markup** field
is the last field of the right column, in the group with **Sales Price** and **Cost**, after
**Barcode** (and after **Company**, in multi-company databases).

Type the percentage as a number: for a 25% markup, type **25**. The field does not show the % sign.
Save the product.

![Product form of Laptop business 14 inch, General Information tab: Sales Price 4,500.00 lei, Cost 3,600.00 lei and Trade Markup 25.00, with the three fields highlighted](static/description/en/01_produs_adaos_comercial.png)

The field is on the product, not on the variant: all the variants of a product have the same trade
markup. Odoo does not check the value and does not change the sales price.

**Step 2 — Check the change history in the chatter**

Odoo tracks the changes of the **Trade Markup** field. Each time you save a new value, the product
chatter gets a line with the user, the time, the old value and the new value.

![Product Laptop business 14 inch with the chatter on the right: the Administrator line shows the change 20.00 → 25.00 on Trade Markup; the chatter line and the Trade Markup field are highlighted](static/description/en/02_istoric_adaos_comercial.png)

**Note:** installed alone, this module does not change the sales price. To recompute the sales price
from the last purchase price and the trade markup, install `deltatech_purchase_price` and enable
**Purchase → Configuration → Settings → Update list price**.
