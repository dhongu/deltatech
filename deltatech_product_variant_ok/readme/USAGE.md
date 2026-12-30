## Retire a variant

1. Open *Sales > Products > Product Variants* and choose the variant. The menu is there when variants are enabled
   in the settings.
2. Untick *Variant Can Be Sold* or *Variant Can Be Purchased*. Save.

![Variant XL of the product Tricou polo din bumbac: Variant Can Be Sold is unticked and Variant Can Be Purchased is ticked, while the Sales and Purchase boxes of the product stay ticked](static/description/en/01_varianta_bife.png)

Products without attributes do not show the checkboxes. For them, use the checkboxes of the product.

## Change several variants at once

1. Open the column menu in the list header and show the two columns.
2. Select the rows and change the value.

![Product Variants list with the columns Variant Can Be Sold and Variant Can Be Purchased: sizes L, M and S have both ticked, size XL only the purchase box](static/description/en/02_lista_variante.png)

## Find the retired variants

1. Remove the *Sales* filter from the search bar. It hides the products with all variants retired.
2. Use the *Retired from Sales* or *Retired from Purchases* filter.

![Search menu with the Retired from Sales filter selected; the list shows the retired variants of both products](static/description/en/03_filtru_retrase.png)

## The product stays in step

When you untick the last variant, Odoo unticks the product too. When you tick the product again, Odoo ticks all its
variants.

![Product Hanorac colecția de iarnă with its four variants retired from sales: the Sales box is unticked automatically and the Purchase box is still ticked](static/description/en/04_produs_debifat.png)

## The retired variant on a quotation

1. Create a quotation and show the *Product Variant* column of the order lines.
2. Click *Add a product* and search in that column. The retired variant is not listed.

![Quotation: the search for Tricou in the Product Variant column offers only sizes L, M and S, not the retired XL](static/description/en/05_cautare_in_comanda.png)
