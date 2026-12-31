There is nothing to configure: install the module and keep the products you sell at the till
marked as available in the Point of Sale.

1. A register is open and selling. A product put on the order has its current price
   (89.90 lei, VAT included, in the example).

   ![Register sales screen: the order holds one Cafea boabe 1 kg line at 89.90 lei, highlighted](static/description/en/01_pos_pret_vechi.png)

2. Without closing the register, change the *Sales Price* of the product in the backend
   (*Point of Sale > Products > Products*, or from *Inventory* / *Sales*) and save. The new
   price is pushed at once to every open register that sells the product. Changing the *Cost*
   on the product form is pushed the same way.

   ![Product form of Cafea boabe 1 kg: the Sales Price field, highlighted, holds the new value 82.56 lei, that is 99.90 lei incl. taxes](static/description/en/02_pret_nou_produs.png)

3. On the register that stayed open, add the product again: the new line has the new price,
   without reloading the page after the save. Lines already on the order keep the price they were added with;
   delete and re-add them if the order must be charged at the new price.

   ![Same sales screen, after the save and without a reload: the old line at 89.90 lei and the new line, highlighted, at 99.90 lei; the total is 189.80 lei](static/description/en/03_pos_pret_actualizat.png)

4. A cost changed directly on the variant is pushed too: saved on the variant form
   (*Inventory > Products > Product Variants*), imported, or updated by stock valuation when a
   receipt is validated (average cost). In the example, the *Cost* of the variant goes from
   50.00 lei to 55.00 lei.

   ![Variant form of Cafea boabe 1 kg: the Cost field, highlighted, holds the new value 55.00 lei, before saving](static/description/en/04_cost_varianta.png)

   On the register that stayed open, without a reload, the *Product Info* window (long press on the
   product) shows the new cost and margin, and the order cost uses it as well. Cost and margin show
   on the register only when the *Margins & Costs* option is enabled in the Point of Sale settings.

   ![Open register, Product Info window of Cafea boabe 1 kg: under Financials, Cost 55.00 lei and Margin 27.56 lei (33.38%); under Order, Total Cost 110.00 lei for the two order lines](static/description/en/05_pos_info_cost.png)

Notes:

- A product of one company is pushed only to that company's registers. For a product shared
  between companies, each register receives the cost of its own company.
- Pricelist changes (discounts, customer prices) are not pushed; they show after the register
  page is reloaded.
- A cost changed directly on the variant (saved on the variant form, imported, or updated by
  stock valuation on a receipt) is pushed as well.
