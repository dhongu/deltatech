## Set the rules on the product

1. Open **Sales → Products → Products** and select the product.
2. On the **Sales** tab, in the **Quantity** group, fill in:
   - **Qty Multiple**: the sale quantity is rounded up to a multiple of this value. `0` or `1` means no multiple is enforced.
   - **Qty Minim**: the minimum sale quantity. `0` means no minimum is enforced.

The values can also be filled in when the product is created. For a product with several variants, set them on each variant, in the **Quantity** group of the variant form.

Rules are expressed in the product's default unit of measure and are converted automatically to the unit of the sale line.

![Product form, Sales tab: the Quantity group with Qty Multiple 5.00 and Qty Minim 10.00 highlighted](static/description/en/01_produs_cantitati.png)

## Sell the product

1. Open **Sales → Orders → Quotations** and create a quotation.
2. Choose the customer and add the product.

The quantity is corrected as soon as the product or the quantity changes, and also on import or when a line is created or edited by an integration: first raised to the minimum, then rounded up to the first valid multiple. With a minimum of 10 and a multiple of 5, a request for 7 becomes 10, 12 becomes 15 and 20 stays 20. Zero or negative quantities are left unchanged.

Changing only the unit of measure of a line keeps the quantity entered (12 Units changed to Pack of 6 becomes 12 packs); the rules are then checked in the new unit.

![Quotation for Ferma Verde SRL with two Cutie șuruburi M8 lines: quantities automatically corrected to 10.00 (7 requested, raised to the minimum) and 15.00 (12 requested, rounded up to the multiple of 5)](static/description/en/02_comanda_cantitati_corectate.png)
