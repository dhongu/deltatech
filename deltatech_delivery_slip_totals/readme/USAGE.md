## Choose the parts to print

1. Fill in the weight on all products. A product without a weight counts as 0. For the number of packages, turn on
   *Packages* in the Inventory settings.
2. Open *Inventory > Configuration > Settings*, section *Shipping*. All parts are printed by default. To leave one
   out, tick its *Hide ... on Delivery Slips* option and save.

![Inventory settings, Shipping section: the four Hide options of the module, all unticked and highlighted](static/description/en/01_setari_aviz.png)

## Prepare the delivery

Open the delivery. Before the validation the totals use the reserved quantities, after it the delivered ones.

While the delivery is *Ready*, the *Print* button prints the picking operations, without totals. To print the delivery
slip before the validation, open the *⋮* menu next to the delivery number and choose *Print > Delivery Slip*.

![Ready delivery with tables in Units, handles in Dozens and sand in kg, packed in COLET-001 and COLET-002; the Unit column and the Validate button are highlighted](static/description/en/02_livrare.png)

Click *Moves* to check the package of each line.

![Detailed operations with the Destination Package column highlighted: COLET-001 for the table, COLET-002 for the handles and the sand](static/description/en/03_colete.png)

## Print the delivery slip

Validate the delivery, then click *Print*. The totals are below the products, and the block for names,
dates and signatures is at the end. A delivery signed in Odoo prints that signature instead of the block.

![Printed delivery slip: total quantity 4.00 Units, 2.00 Dozens, 12.50 kg, total weight 106.50 kg, 2 packages, then the Handed over by and Received by blocks with name, date and signature](static/description/en/04_aviz_totaluri.png)
