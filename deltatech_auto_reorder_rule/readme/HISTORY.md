## 18.0.0.1.7 (2026-12-04)

- **Fix: the system parameter `dont_auto_create_rule` set to `False` stopped
  the automatic creation.** Any value, `False` included, turned it off. The
  parameter is now read as a boolean: `True`, `1` or `yes` stop the automatic
  creation, anything else keeps it on. `use_auto_instead_of_manual_rules` is
  read the same way, so `false` in lowercase no longer raises an error.

## 18.0.0.1.6 (2026-10-22)

- Listed on Odoo Apps as *Auto Reorder Rules* (was *Deltatech Auto Reorder Rule*). The technical name `deltatech_auto_reorder_rule` does not change.
