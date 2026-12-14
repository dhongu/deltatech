## 20.0.1.0.4 (2026-12-14)

- Fixed #3983: a quantity formula on the bill of an intermediate product could not be saved
  when it divided by a characteristic inherited from the root product, because that value
  stands at 0 on save. Errors that only follow from such placeholder values are now left to
  the explosion, which checks the formula against the real configuration; unknown attribute
  codes and syntax errors are still rejected on save.

## 20.0.1.0.3 (2026-12-14)

- Fixed #3982: a quantity formula on a nested kit bill of material was
  ignored when no line of the root bill had a formula. Component
  quantities now follow the formulas at every kit level.

## 20.0.1.0.2 (2026-10-22)

- Listed on Odoo Apps as *BoM Quantity Formulas* (was *MRP BoM Formula*). The technical name `deltatech_mrp_bom_formula` does not change.

## 19.0.1.0.1 (2026-09-30)

- New module icon in the flat style of the other modules; it replaces the old one.
