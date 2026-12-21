## 19.0.1.0.5 (2026-12-21)

- The Sales Analysis menus (Sales > Reporting > Sales / Salespersons / Products / Customers) and
  Invoicing > Reporting > Invoice Analysis are now hidden for a user in neither report group. The
  groups were set only on the report actions, which Odoo does not use to hide menus
  (dhongu/deltatech#4220).

## 19.0.1.0.4 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.3 (2026-11-17)

- Consultant sheet (`readme/FISA_CONSULTANT.md`), `readme/USAGE.md` and screenshots.
- DESCRIPTION.md no longer says that the report menus are hidden for a user in neither group: the
  menus stay visible and the reports open empty (dhongu/deltatech#4220).
- Apps banner: "Applies to dashboards and exports too" instead of "Reporting menus hidden per user".
- Romanian translation of the "Restrict Reports" privilege field on the user form.

## 19.0.1.0.2 (2026-11-14)

- Apps Store banner: the "Odoo Online" badge shows that the module has no Python code and installs on
  Odoo Online.

# 19.0.1.0.1

- Own module icon, instead of the generic gears it had.

# History

## 19.0.1.0.0

- Ported from 18.0 (18.0.1.0.0).
- Fixed two 19.0 breaking changes: `res.groups.category_id` was removed (a
  group's module category is now set via a `res.groups.privilege` record's
  `category_id`, referenced from the group through `privilege_id`), and
  `ir.actions.act_window.groups_id` was renamed to `group_ids`.
