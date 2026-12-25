## 19.0.1.1.5 (2026-12-25)

- **Website Check Quantity** is now unticked by default: installing the module no longer disables
  the minimum and multiple quantity rules on backend orders.
- Existing databases are not changed: the box stays ticked on the products where it already is,
  because a user choice cannot be told apart from the old default. To untick it in bulk: open the
  product list, select the products, *Actions > Export*, tick **I want to update data
  (import-compatible export)**, add the field **Website Check Quantity**, export, set the column to
  `False` in the file, then import the file back.

## 19.0.1.1.4 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.1.3 (2026-10-18)

- Fix "Could not destroy interaction QuantityInfoPopover" when entering the website editor
  after changing a variant: the cleanup disposed a popover already replaced on combination
  change.

## 19.0.1.1.2 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.1.1.1 (2026-09-29)

- Own module icon, instead of the generic gears it had.
