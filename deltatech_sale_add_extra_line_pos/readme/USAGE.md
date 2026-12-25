**Step 1 — Set the extra product**

1. Open the main product from **Point of Sale → Products → Products**.
2. On the **Sales** tab, group **Extra Line**, select the **Extra Product**.
3. Enter the **Extra Qty**: the quantity of the extra product for one unit of the main product.
4. Make sure that the extra product can be sold and is available in the point of sale. If the point of
   sale is limited to some categories, the extra product must be in one of them. If not, the register
   does not add it.
5. Reload the registers that are already open.

![Product form, Sales tab, with the Extra Product and Extra Qty fields highlighted](static/description/en/01_configurare_produs.png)

**Step 2 — Add the product to the order**

Click the product or scan its barcode. The register adds the line of the extra product below it.

![Register order with a bottle of water and the deposit line added automatically](static/description/en/02_adaugare_produs.png)

**Step 3 — Change the quantity**

Change the quantity of the main product. The register calculates the quantity of the extra line again. If more products
use the same extra product, the order has only one extra line, with the total quantity.

![Register order with two drinks and one deposit line with the total quantity](static/description/en/03_modificare_cantitate.png)

**Step 4 — Remove a product**

Remove the main product. The quantity of the extra line decreases. If no other product needs the extra line, the register
removes it.

![Register order after the water was removed: the deposit line follows the remaining product](static/description/en/04_stergere_linie.png)

**Step 5 — Return products from a receipt**

1. Open **Orders**, select the **Paid** filter and select the receipt.
2. Select the main product and enter the quantity to return. The register fills in the quantity of the extra line. You can
   change it.
3. Click **Refund**.

If the receipt has a return that is not paid yet, finish that return first. Until then, the register does not add the extra
line to a second return.

![Paid receipt with one bottle to return and the deposit quantity filled in automatically](static/description/en/05_retur_de_pe_bon.png)

**Step 6 — Take the payment**

Take the payment as usual. The extra product is a separate line, with its own price and tax.

![Payment screen with the total that includes the deposits](static/description/en/06_plata.png)

**Lines added by the cashier**

The cashier can also add the extra product by hand, for example with a negative quantity for empty bottles. This line stays
separate and keeps its quantity.
