## 20.0.0.1.2 (2026-12-04)

- Migration to Odoo 20. Core now lists, per attribute, only the values of the products matching the
  category and the search (`pavs_per_attribute`); the module narrows them further with the other
  selected filters, through `_get_additional_shop_values` instead of overriding `shop` and the
  `filter_*` templates.
- Faceted narrowing: an attribute that is already filtered ignores its own selection, so several values
  of the same attribute can be ticked (fixes dhongu/deltatech#4536).
- The interaction that kept the expanded filters, the mobile panel and the scroll position across the
  page reload is removed: in Odoo 20 selecting a filter no longer reloads the page and core restores
  that state itself.

## 19.0.0.1.2 (2026-10-22)

- Listed on Odoo Apps as *Shop Attribute Filters* (was *Website Sale Attribute Filter*). The technical name `deltatech_website_sale_attribute_filter` does not change.

## 19.0.0.1.1

- Own module icon, instead of the generic gears it had.

## 19.0.0.1.0

- Preserve the attribute filter UI state across the page reload that Odoo
  triggers when a filter value is selected: expanded attribute accordions stay
  open, the mobile off-canvas filter panel reopens automatically, and the scroll
  position is restored. The customer no longer has to reopen the filter
  selectors after every selection.
