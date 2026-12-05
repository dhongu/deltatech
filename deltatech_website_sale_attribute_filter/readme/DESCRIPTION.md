Features:

- Dynamically filters product attribute values on the website shop page based on the products currently found
  (the current category, search and selected filters — other attributes, tags, price, on sale / in stock —
  across all result pages). Odoo 20 itself only narrows the values to the category and the search.
- Ensures that only relevant attribute values (those used by the products found) are shown in the filter sidebar and
  off-canvas menu; values that no product found uses, including values no product uses at all, are hidden.
- Supports all standard Odoo attribute display types:
    - Select dropdowns
    - Radio buttons
    - Pills
    - Multi-select (Checkboxes)
    - Color attributes
    - Image attributes
- Automatically updates filters when searching or navigating categories.
- Faceted narrowing: for an attribute that is already filtered, only its own selection is ignored, so several
  values of the same attribute can be combined; the selected values always stay visible.
- Optimized for performance by efficiently identifying active attribute values from the product template attribute lines.
- Compatible with Odoo's standard eCommerce layout and responsive off-canvas filters.
