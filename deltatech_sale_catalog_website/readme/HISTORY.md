## 20.0.1.0.6 (2026-12-24)

- Migration to 20.0.
- The product image sits left of the card menu, so the menu does not cover it.

## 19.0.1.0.6 (2026-12-22)

- Fix: with more website categories than the panel limit (200) the category tree was cut
  without any message and sub-categories whose parent fell out disappeared; the panel now
  shows the standard "Too many items to display." message, like the other search panels.
- Fix: the full-size image could show the old picture from the browser cache after the
  product image was changed.
- The product image can be opened from the keyboard (Tab, then Enter or Space).
- The zoom dialog title is the product name instead of the generic "Product".

## 19.0.1.0.5 (2026-12-06)

- Fix: the Sales product catalog opened from an order failed with an OwlError
  (`setSelectedSection is not a function`); the catalog search model now extends the one of
  `account`, which keeps the order sections panel working.
- Romanian translation (the module had none).
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.0.4 (2026-10-22)

- Listed on Odoo Apps as *Sales Catalog by Website Category* (was *Sale Catalog Website Categories & Image Zoom*). The technical name `deltatech_sale_catalog_website` does not change.

## 19.0.1.0.3 (2026-10-04)

- Add unit tests covering the Sales catalog action views and the website-category search panel range.

## 19.0.1.0.2 (2026-09-30)

- New Apps Store banner, with the module icon, instead of the old one.

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
