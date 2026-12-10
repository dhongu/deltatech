- Features:

  - Display product page using internal code, also for the code of a
    variant (the page opens with that variant selected)
  - Display product code in product page
  - Display product code in search results
  - Fast search when several product codes are pasted at once in the shop
    search box (finds any matching product instead of requiring all codes
    to match the same product)
  - Optional exact-phrase search, for catalogues whose codes contain
    spaces (OEM part numbers such as ``352 030 15 97``)

- Usage:

  - Use link: /shop/product-code/\<code\>

- Configuration (Website > Configuration > Settings, *Product Search*):

  - ``website_search.min_term_length`` (default ``3``): search terms
    shorter than this are ignored, since they cannot use the trigram
    indexes and only slow down the search.
  - ``website_search.multi_code_min_terms`` (default ``4``): minimum
    number of code-looking terms (e.g. ``AMAT1-12345``) pasted together
    before the fast multi-code search kicks in. Set to ``False`` or ``0``
    to disable it and fall back to the regular search.
  - ``website_search.exact_phrase`` (default ``False``): search the whole
    term as a single string instead of splitting it on spaces. Enable it
    for catalogues whose codes contain spaces, so that searching
    ``352 030 15 97`` returns the product with that code, without the
    products that only hold its groups in other places (one group in the
    name, another in a different code). If no product
    matches the whole term, the regular per-term search is used as a
    fallback. Only terms containing a digit are treated this way: a term
    made of words alone (``Lant CLAAS``) is a description rather than a
    code, so its words keep being searched separately.
  - ``website_search.standalone_code_min_length`` (default ``5``): only
    used while exact-phrase search is on, to tell a pasted list of whole
    codes from the groups of a single spaced code. Terms shorter than this
    are taken to be groups of one code, so they are never ORed together.
    Set to ``False`` or ``0`` to accept terms of any length as codes.
