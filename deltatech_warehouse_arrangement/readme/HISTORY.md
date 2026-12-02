## 19.0.0.1.10 (2026-12-02)

- Fix the Change lot wizard: the menu action now opens it in a dialog (`target="new"`), so the **Apply** and **Reset**
  buttons are shown and the lot arrangement can be changed from the screen. After **Apply** a confirmation is shown
  and a fresh wizard opens for the next scan; **Reset** clears the scan. The technical "Barcode Scanned" field is
  hidden with `d-none` (the scanner widget stays mounted, so scanning keeps working). Refs #3949.
- Complete the Romanian translation (`i18n/ro.po`) for the wizard, location levels and rack labels. Refs #3949.
- Change lot wizard: **Apply** without a scanned lot or rack now shows an error instead of closing silently.
- Refresh the Change lot screenshots (RO and EN) to show the dialog with the Apply/Reset buttons.
- Consultant sheet and usage guide: removed the "Odoo 19: Apply/Reset missing" note, now obsolete (#4371).

## 19.0.0.1.9 (2026-11-30)

- Fix the duplicate rack barcode crash in the lot change location wizard: rack barcodes are now unique
  (a duplicate is rejected on save) and, for duplicates already stored, scanning the code shows a clear error
  instead of "Expected singleton".
- Fix the storehouse on stock quants: it now follows the lot (like zone, shelf, section and rack), so moving a lot
  to a rack of another storehouse updates the stock report and the grouping by storehouse; quants without a lot keep
  the product storehouse. Existing quants are recomputed on update.

## 19.0.0.1.8 (2026-10-04)

- Fix the full name of storehouses: it showed only the stock location name, without the storehouse name.
- Fix the full name of zones, shelves, sections and racks when a parent level is not set: the missing level is
  now skipped instead of raising an error when the record name was displayed.
- Fix lot creation: locations given explicitly for the lot are no longer replaced by the product's ones
  (ARRANGE-002), each lot in a batch now takes the locations of its own product, and creating a lot without a
  product no longer fails with an internal error.
- Lot change location wizard: scanning a new lot clears the rack chosen for the previous one, so it cannot be
  applied to the wrong lot by mistake (ARRANGE-001); an ambiguous lot name now shows an error instead of being
  ignored.

## 19.0.0.1.7 (2026-10-04)

- Add unit tests covering the location hierarchy names, lot location defaults on create,
  the lot location update on stock moves into/out of the master location and the
  lot change location barcode wizard.

## 19.0.0.1.6 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.0.1.5 (2026-09-24)

- Romanian translations for the messages recovered in the previous release
  (messages that babel could not extract while the file contained an f-string
  inside `_()`); the `.pot` now lists them too.

## 19.0.0.1.4 (2026-09-24)

- Translatable messages built with f-strings inside `_()` / `self.env._()` now use a
  fixed text with named placeholders. An f-string can never be translated, and
  babel stopped at the first one, dropping every other message of the file from the
  `.pot`: those messages are now exported for translation again.

## 19.0.0.1.3 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.
