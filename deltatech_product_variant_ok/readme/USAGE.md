## Retire a variant

1. Open *Sales > Products > Products* and open the product.
2. Press the *Variants* button and choose the variant. The button is there when variants are enabled in the settings
   and the product has two or more variants.
3. Untick *Variant Can Be Sold* or *Variant Can Be Purchased*. Save.

![Variant XL of the product Tricou polo din bumbac: Variant Can Be Sold is unticked and Variant Can Be Purchased is ticked, while the Sales and Purchase boxes of the product stay ticked](static/description/en/01_varianta_bife.png)

Products without attributes do not show the checkboxes. For them, use the checkboxes of the product.

## Change several variants at once

1. In the variant list of the product, open the column menu in the list header and show the two columns.
2. Select the rows and change the value.

![Product Variants list with the columns Variant Can Be Sold and Variant Can Be Purchased: sizes L, M and S have both ticked, size XL only the purchase box](static/description/en/02_lista_variante.png)

## Find the retired variants

1. In the variant list, remove the *Product* filter from the search bar, to see the variants of all products.
2. Use the *Retired from Sales* or *Retired from Purchases* filter.

The *Products* list of Sales starts with the *Sales* filter, which hides the products with all variants retired.
Remove it to open such a product.

![Search menu with the Retired from Sales filter selected; the list shows the retired variants of both products](static/description/en/03_filtru_retrase.png)

## The product stays in step

When you untick the last variant, Odoo unticks the product too. When you tick the product again, Odoo ticks all its
variants.

![Product Hanorac colecția de iarnă with its four variants retired from sales: the Sales box is unticked automatically and the Purchase box is still ticked](static/description/en/04_produs_debifat.png)

## The retired variant on a quotation

1. Create a quotation. In the column menu of the order lines, tick *Product Variant*. The field is shown in the
   *Description* column.
2. Click *Add Line* and search in that field. The retired variant is not listed.

![Quotation: the search for Tricou in the Product Variant field offers only sizes L, M and S, not the retired XL](static/description/en/05_cautare_in_comanda.png)
