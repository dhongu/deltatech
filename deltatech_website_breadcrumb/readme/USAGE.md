1. Go to *Website > Configuration > Settings*, section **eCommerce**. **Product Name in Breadcrumb**
   is checked by default: the breadcrumb of the product page ends with the product name. Uncheck it
   when the page title, right under the breadcrumb, already shows the name, and save.

   ![Website settings, section eCommerce: Product Name in Breadcrumb (1), checked](static/description/en/01_setari_fir_navigare.png)

2. On the product (*Website > eCommerce > Products*, tab **Sales**, group **eCommerce Shop**), the
   **Categories** field gives the breadcrumb. When the product has several categories, the first one
   available on the current website is used (with `deltatech_website_shop_snippets`, one shown in the
   category menu is preferred).

   ![Product form, tab Sales, group eCommerce Shop: Categories (1) with the category Electronics / TV accessories / Cables](static/description/en/02_produs_categorii_magazin.png)

3. On the product page in the shop, the breadcrumb shows **Products**, every parent category down to
   the category of the product, each one a link, then the product name. It is the same whatever page
   the visitor came from.

   ![Product page: breadcrumb Products / Electronics / TV accessories / Cables / HDMI cable 2 m (1)](static/description/en/03_pagina_produs_fir_complet.png)

4. A product without an eCommerce category still shows **Products**, then its name.

   ![Product page of a product without category: breadcrumb Products / Gift card 100 lei (1)](static/description/en/04_produs_fara_categorie.png)

5. With **Product Name in Breadcrumb** unchecked, the breadcrumb ends with the category and the name
   is shown only by the page title.

   ![Product page with the setting unchecked: breadcrumb ending with Cables (1), the name in the page title (2)](static/description/en/05_fir_fara_nume_produs.png)
