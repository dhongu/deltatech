The module has no settings: once installed, the shop refuses the listing pages that do not exist.

1. The last real page of a listing is served as usual. Here the category holds 9 products at 4 per
   page, so page 3 is the last one and the pager shows 1, 2, 3.

   ![Shop category page 3 answered with 200 OK (1): one product left and the pager 1, 2, 3 (2) with page 3 active](static/description/en/01_ultima_pagina_reala.png)

2. The page after the last one (`/page/4`) answers **404** with the website's *page not found*
   screen, instead of the content of page 3 with a `200` that crawlers would keep following.

   ![The address of page 4 answered with 404 Not Found (1) and the website page-not-found title (2)](static/description/en/02_pagina_inexistenta_404.png)

3. An invalid sort order in the address (for example `/shop?order=1034054500`, sent by crawlers)
   also answers **404**, instead of a server error (`500`). The sort options offered by the shop
   keep working.

   ![The shop address with an invalid order parameter answered with 404 Not Found (1) and the page-not-found title (2)](static/description/en/03_sortare_invalida_404.png)

There is no fixed page limit: the requested page is compared with the real page count of each
listing (category, search, filters, products per page). The response code can be checked with the
browser developer tools (**Network** tab) or with `curl -I <url>`.
