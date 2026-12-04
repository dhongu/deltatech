## 20.0.1.1.0 (2026-12-04)

- Migration to 20.0: the breadcrumb links use the nested category URLs of 20.0
  (`category.website_url`) and keep the classes of the standard breadcrumb
  (`o_wsale_breadcrumb m-0 p-0`); the product name is rendered with `t-field`.

## 19.0.1.1.0 (2026-10-21)

- *Product Name in Breadcrumb* website setting (on by default): off, the
  breadcrumb of the product page ends with the category, the page title right
  under it showing the name.
- *Products* is shown also for a product without a category (the breadcrumb was
  then only the product name, repeating the title).
- The category of the breadcrumb is one shown in the category menu when the
  product has one: campaign categories hidden in the menu
  (`deltatech_website_shop_snippets`) are passed over.

## 19.0.1.0.2 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.0.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
