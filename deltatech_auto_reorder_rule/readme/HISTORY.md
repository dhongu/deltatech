## 20.0.0.1.13 (2026-12-18)

- **Fix: the system parameter `use_auto_instead_of_manual_rules` works again.**
  The port dropped it, so every generated rule was *Manual* even when the
  parameter was enabled; the scheduler skipped them and the products sold
  without stock never reached a request for quotation. With the parameter set
  to `True`, the rules created on product save and by *Create rule* are
  *Automatic* again. Existing rules are not changed and the Rules Wizard keeps
  the trigger chosen in it.

## 20.0.0.1.12 (2026-12-03)

- **Fix (#3364): a rule in one warehouse no longer blocks the others.** Create
  rule skipped the product entirely when it already had a rule in any
  warehouse of the company, so a warehouse enabled later never got its rule.
  Each warehouse is now checked separately: missing rules are created, the
  existing ones are kept and no duplicates are added.
- **Fix (#3366): the Rules Wizard creates the rules in the company of each
  location.** Selecting a location of another allowed company failed with a
  company inconsistency error; the rule now gets the company of its location
  and an auto-rule route of that company (or without company).
- **Fix (#3830): the Rules Wizard skips non-stocked variants**, like *Create rule* does since 20.0.0.1.11; a kit bill
  of materials is no longer refused because the wizard added a reordering rule on the product.
- Consultant sheet and usage guide describe the per-warehouse rules and the wizard (company of the location,
  non-stocked variants skipped).

## 20.0.0.1.11 (2026-10-27)

- Reordering rules are created only for storable products. Non-stocked goods no longer get a
  rule, so a kit bill of materials can be created for them (Odoo forbids kits with reordering rules).

## 20.0.0.1.10 (2026-10-22)

- Listed on Odoo Apps as *Auto Reorder Rules* (was *Auto Reorder Rule*). The technical name `deltatech_auto_reorder_rule` does not change.

## 19.0.0.1.9 (2026-10-16)

- Development status raised from Beta to Production/Stable: the module has been in
  production use at customers for a long time.

## 19.0.0.1.8 (2026-10-11)

- Docs: emoji symbols added to the bold headings of the module description, for a uniform look on the Odoo Apps page. No code change.

## 19.0.0.1.7 (2026-10-09)

- Apps Store banner (banner.json).

## 19.0.0.1.6 (2026-10-03)

- **Fix (REORDER-001): automatic reordering rules are created in the active
  company.** Warehouses and existing rules were searched in the default
  company of the user, so a product created while working in another company
  got a rule on a location of the default company (rejected with a company
  inconsistency error) or no rule at all. The rules now use the company of the
  product or, for shared products, the active company: its warehouses, its
  existing rules and an auto-rule route of that company (or without company);
  the generated rules carry that company.

## 19.0.0.1.5 (2026-10-02)

- **Fix (REORDER-004): the Rules Wizard no longer crashes on save.** Creating
  reorder rules from the product wizard failed with `Invalid field
  'qty_multiple'`, because the field no longer exists on
  `stock.warehouse.orderpoint` in Odoo 19. The wizard no longer sends it (the
  value was always 0); product, location, min/max quantity and trigger are set
  as before.

## 19.0.0.1.4 (2026-09-29)

- Own module icon, instead of the generic gears it had.
