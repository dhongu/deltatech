## 19.0.1.1.8 (2026-12-16)

- [FIX] Changing only the unit of measure on a saved sale line no longer converts the quantity
  (1 Unit changed to Dozens was saved as 0.08 Dozens, although the form showed 1). The quantity
  entered is kept, as in standard Odoo; the minimum and the multiple still apply, converted to
  the new unit.

## 19.0.1.1.7 (2026-12-03)

- [DOC] Consultant sheet: values given at creation of a product with several variants do not reach the variants (they are set on each variant afterwards), matching the code (#3950).

## 19.0.1.1.6 (2026-12-03)

- Consultant sheet (`readme/FISA_CONSULTANT.md`), screenshots and demo GIF added; `readme/USAGE.md` written.
  Documentation only: no functional change.

## 19.0.1.1.5 (2026-12-03)

- [FIX] *Qty Multiple* and *Qty Minim* filled when the product is first created were lost (back to 1 and 0); they now reach the variant (#3950).

## 19.0.1.1.4 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.1.1.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.

## 19.0.1.1.2 (2026-09-23)

- Translatable strings in code use `self.env._()` instead of `_()`, the Odoo 19
  convention (pylint-odoo `prefer-env-translation`). The translated messages are
  unchanged.
