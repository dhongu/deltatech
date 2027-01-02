## 19.0.0.2.0 (2027-01-02)

- New website option *Filter Without Page Reload*: after an attribute, a tag or a price is selected, the
  product list and the filters are updated in place, without loading the whole page again. The option is
  off by default, so the existing shops work as before.
- The address of the page follows the selected filters, and the *Back* and *Forward* buttons of the
  browser show the previous and the next selection.
- On mobile, the filters panel stays open while the products are updated.
- If the server does not answer with the product list, the page is loaded as in standard Odoo.

## 19.0.0.1.4 (2026-12-09)

- Several values of the same attribute can be selected again (#4536). The values of an attribute
  that has a selection are computed from the result without that attribute's own selection
  (faceted filtering); before, ticking *Red* hid *Blue* and the other colours.
- A ticked value always stays in the filter, so it can be unticked even when a selection on another
  attribute leaves no product with it.
- The faceted values are computed also when the selection finds no product, so the filter of a
  ticked attribute lists only the relevant values instead of all of them.

## 19.0.0.1.3 (2026-12-04)

- Upgrade from 18.0: the old 18.0 views (`products_attributes`, `o_wsale_offcanvas`,
  `o_wsale_offcanvas_color_attribute`) are removed before the 19.0 templates are loaded.
  The old color view still inherited `website_sale.filter_color_attributes` and rewrote its
  `t-foreach`, so the upgrade stopped with *Element `//t[@t-foreach='a.value_ids']` cannot be
  located in parent view*.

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
