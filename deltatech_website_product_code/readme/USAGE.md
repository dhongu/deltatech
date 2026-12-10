The code shown and searched is the product's **Internal Reference**. On a product with several
variants, set it on each variant: Odoo keeps it on the product itself only when there is a single
variant. Variant codes are found by the search, but the `/shop/product-code/<code>` link opens
only products whose code is set on the product itself.

1. The search options are in *Website > Configuration > Settings*, section *Product Search*:
   *Search The Whole Term* (off by default) for codes written with spaces, with *Shortest Standalone
   Code* below it, *Pasted Code Lists* (4) and *Shortest Search Term* (3).

   ![Website settings, Product Search: Search The Whole Term ticked (1) with Shortest Standalone Code 5 below it, Pasted Code Lists 4 (2) and Shortest Search Term 3 (3)](static/description/en/01_setari_cautare_produs.png)

2. `/shop/product-code/<code>` opens the product with that code. The link redirects to the usual
   product page, which shows *Code:* under the name. An unknown code, or the code of an unpublished
   product, gives a 404 page. On a shop restricted to signed-in users, visitors are sent to the
   login page.

   ![Product page of Engine oil filter opened from /shop/product-code/FU-10245: Code: FU-10245 (1) under the name, then the price and Add to cart](static/description/en/02_link_cod_produs.png)

3. In the shop, the code is shown under the name of each product that has one.

   ![Shop, All products, four per row: FU-10245 under Engine oil filter and PF-20481 under Front brake pads (1); Drive belt, with variants, shows no code](static/description/en/03_magazin_cod_sub_nume.png)

4. The search suggestions show the code in brackets before the name.

   ![Shop search box with PF-2048 typed and the suggestions (1): [PF-20483] Front brake disc, [PF-20481] Front brake pads, [PF-20484] Pad wear sensor and [PF-20482] Rear brake pads, each with its price](static/description/en/04_sugestii_cautare_cod.png)

5. A list of codes pasted in the search box finds every product having any of them. It applies from
   *Pasted Code Lists* terms (4) that all look like codes: at least 3 characters (letters, digits,
   `-`, `_`, `.`, `/`), starting with a letter or a digit and holding a digit. The result count and
   the pages cover every matching product, in the chosen sort order.

   ![Search results for PF-20481 PF-20482 PF-20483 PF-20484: the search box (1) with 4 result(s) and the four products (2) with their codes](static/description/en/05_cautare_lista_coduri.png)

6. With *Search The Whole Term* on, a code written with spaces is matched as one string: searching
   `352 030 15 97` returns the product with that code, without the products that only hold its
   groups in other places, such as *Bracket 352 030*.
   When no product holds the whole term, the regular search is used. A term made of words only
   keeps being searched word by word.

   ![Search results for 352 030 15 97: the search box (1) with 1 result(s) and a single product (2), Pivot bushing, with the code 352 030 15 97](static/description/en/06_cautare_cod_cu_spatii.png)

For integrations, `/shop/products-json` (JSON-RPC) and `/shop/products-search` return up to 10
published products found by name, description or variant code, with their code, price, categories
and images. They return nothing to visitors of a shop restricted to signed-in users.
