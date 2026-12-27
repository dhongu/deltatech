## 19.0.1.0.6 (2026-12-27)

- New Apps Store banner with a 3D scene: goods returned to the vendor and the negative quantity turned
  into a credit note. No code change.

## 19.0.1.0.5 (2026-12-24)

- The vendor credit note filled from a purchase order line gets the right sign: its total was
  negative and the expense was debited instead of credited (dhongu/deltatech#4121).
- An order line added to a vendor bill or credit note in a foreign currency keeps its amount in
  that currency, instead of zero.
- A purchase order with sections or notes can be selected on the vendor credit note: it raised an
  error before.
- Added the consultant sheet and the usage page, with screenshots.

## 19.0.1.0.4 (2026-12-10)

- Added the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.3 (2026-10-09)

- Opening the vendor bills from a purchase order with negative quantities to invoice
  now proposes a vendor credit note again: the context key is `default_move_type`
  (`default_type` was ignored since the field rename).

## 19.0.1.0.2 (2026-09-29)

- Own module icon, instead of the generic gears it had.
