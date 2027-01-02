The module works without configuration: once installed, the attribute filters of the shop show only the
values used by the products found.

1. An attribute can carry values that no published product uses, such as *Green* here
   (*Website > eCommerce > Products > Attributes*).

   ![Attribute form of Colour: Display Type Color (1) and five values (2), Red, Blue, Black, White and Green; Green still has the Add to products button](static/description/en/01_atribut_valori.png)

2. On *All products*, the filters list only the values used by the products: four colours and the
   sizes S, M, L, XL. Green and XXL are hidden.

   ![Shop, All products: the filters (1) show four colours and the sizes S, M, L, XL](static/description/en/02_magazin_toate_produsele.png)

3. In a category, the filters follow its products: *T-shirts* shows only red and blue, sizes S and M.

   ![Category T-shirts: the active category (1) and the filters (2) with only red and blue, sizes S and M](static/description/en/03_categorie_valori_filtrate.png)

4. After a search, the filters show only the values of the products found. When a value is selected,
   the page reloads and the expanded filter sections, the mobile filters panel and the scroll position
   are kept.

   ![Search results for hooded: the search box (1) and the filters (2) with only black and white, sizes L and XL](static/description/en/04_cautare_valori_filtrate.png)

5. Several values of the same attribute can be combined. After ticking *Red*, the *Colour* filter still
   lists all four colours, so a second one can be ticked, while *Size* narrows to the sizes of the red
   products. The shop then lists the products of any ticked colour.

   ![All products with Red ticked: the filters (1) with all four colours, red ticked, and sizes S and M only](static/description/en/05_doua_valori_acelasi_atribut.png)

## Filter without page reload

1. Open *Website > Configuration > Settings* and select the website.
2. In the shop section, enable *Filter Without Page Reload* and save.

   ![Website settings: the option Filter Without Page Reload (1), enabled](static/description/en/06_setare_fara_reincarcare.png)

3. In the shop, select an attribute value, a tag or a price range. The product list and the filters change,
   and the rest of the page stays in place. On mobile, the filters panel stays open.

   ![Shop filtered in place: Red selected in the Colour filter (1), the tag On sale ticked (2) and the Price Range filter (3); only the Sports T-shirt is listed](static/description/en/07_filtrare_fara_reincarcare.png)

4. Press *Back* in the browser to return to the previous selection.

Sorting, page numbers, categories and the search box load the page as in standard Odoo.

If the website uses Google Analytics 4 with the enhanced measurement option for *browser history events*,
each selection can also be counted as a page view. This option is set in Google Analytics.

## How the values are computed

The values are computed from all the products found (every result page), after the filters already
selected. For an attribute that has a selected value, its own values are computed without that
selection, and a ticked value always stays listed so it can be unticked.
