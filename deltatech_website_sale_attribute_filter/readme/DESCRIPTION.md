Features:

- Dynamically filters product attribute values on the website shop page based on the products currently found
  (the current category, search and selected filters, across all result pages).
- Ensures that only relevant attribute values (those used by the products found) are shown in the filter sidebar and
  off-canvas menu; values that no product found uses, including values no product uses at all, are hidden.
- Faceted filtering: for an attribute with a selected value, its values are computed without that attribute's own
  selection, so several values of the same attribute (e.g. two colours) can be combined; a selected value always
  stays listed so it can be unticked.
- Supports all standard Odoo attribute display types:
    - Select dropdowns
    - Radio buttons
    - Pills
    - Multi-select (Checkboxes)
    - Color attributes
    - Image attributes
- Optional filtering without page reload, per website: after an attribute, a tag or a price is selected, the product
  list and the filters are updated in place. The page address and the *Back* button keep working, the mobile panel stays
  open, and screen readers announce the number of products found. If the update fails, the page is loaded as usual.
- Automatically updates filters when searching or navigating categories.
- Preserves the filter UI state (expanded attribute accordions, open mobile off-canvas panel, scroll position) across the page reload triggered on each selection (when filtering without page reload is off), so the customer does not have to reopen the filters every time.
- Optimized for performance by efficiently identifying active attribute values from the product template attribute lines.
- Compatible with Odoo's standard eCommerce layout and responsive off-canvas filters.
