## 19.0.1.0.8 (2026-12-11)

- Refreshed the Romanian translation (`i18n/ro.po`) and the `.pot` template.

## 19.0.1.0.7 (2026-12-02)

- Fix: the *Personal Partners* rule now lets a salesperson see the contacts they follow. It used to compare follower subscription ids with the partner id of the user. On existing databases, the update rewrites the rule, which is loaded as no-update data.

## 19.0.1.0.6 (2026-11-30)

- Fix: the *User: All Documents* group no longer replaces its implied groups with *Team Manager*; it only adds *Team Manager* to them. On existing databases, the update restores the standard implied group *User: Own Documents Only*.

## 19.0.1.0.5 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 19.0.1.0.4 (2026-10-22)

- Listed on Odoo Apps as *Sale Team Access Control* (was *Sale Team Access*). The technical name `deltatech_sale_team` does not change.

## 19.0.1.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
