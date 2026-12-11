## 19.0.1.1.8 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.1.7 (2026-12-08)

- Negative stock e-mail: the product is shown as `[code] name`, without empty brackets for
  products that have no internal reference, and the quantity is rounded to the 'Product Unit'
  precision and formatted in the manager's language (`-3.00` instead of `-3.0`).
- The template is `noupdate`: a migration reloads it, together with its translations, on
  existing databases, unless it was customised. This also brings the Romanian subject added in
  19.0.1.1.6.

## 19.0.1.1.6 (2026-12-04)

- Romanian translation of the e-mail template (subject and body) aligned with 19.0.
- Configuration notes use the Odoo 19 labels; outdated images removed.
- Consultant sheet (RO), usage with screenshots and demo GIF for the Apps Store.

## 19.0.1.1.5 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.1.4 (2026-10-12)

- Readme: alt text on the screenshots of the configuration and usage sections. Both sections
  numbered their images from 1, so the generated `README.rst` defined `|image1|` twice and the
  readme generator stopped on the whole repository.

## 19.0.1.1.3 (2026-09-30)

- Description rewritten for the Apps Store: what the module does and why, with separate
  Configuration and Usage sections. Screenshots on the Apps Store page load again (the
  description pointed to `static/description/…`, which the store does not resolve).
  Clearer summary; category moved to Inventory.
- Apps Store banner aligned with the module name and the new description.

## 19.0.1.1.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
