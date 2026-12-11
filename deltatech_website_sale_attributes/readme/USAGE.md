1. Go to *Website > eCommerce > Products > Attributes* (or *Sales > Configuration > Products >
   Attributes*; the menu needs **Variants** enabled in the settings) and open the attribute. In the
   **Attribute Values** tab, set **Visibility** to **Hidden** on the values to keep out of the shop,
   then save. New values are **Visible** by default.

   ![Attribute Color, tab Attribute Values: the Visibility column, with Black and White Visible and Red set to Hidden (1)](static/description/en/01_atribut_vizibilitate_valori.png)

2. The hidden value stays on the products in the back office: here the **Color** line of the product
   (tab **Attributes & Variants**) still has Black, White and Red, so the red variant can still be
   sold from a sales order.

   ![Product form, tab Attributes & Variants: the Color line with Black, White and Red (1)](static/description/en/02_produs_variante_backend.png)

3. On the product page of the shop, the hidden value is left out of the variant selector: only Black
   and White can be chosen.

   ![Product page in the shop: the Color selector (1) with only Black and White](static/description/en/03_pagina_produs_fara_valoare.png)

4. The **Specifications** table further down the product page leaves the hidden value out too, and
   so does the product comparison page (both come from the standard product comparison, extended by
   the bridge module installed automatically with it).

   ![Specifications section of the product page: the Color row (1) with only Black and White](static/description/en/04_specificatii_fara_valoare.png)

5. Limitation: the attribute filters of the shop product list still show the hidden value.

   ![Shop category page: the Color filter still lists Red (1)](static/description/en/05_filtre_magazin_limitare.png)
