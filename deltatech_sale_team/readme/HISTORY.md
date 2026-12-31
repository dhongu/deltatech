## 20.0.1.0.6 (2026-12-25)

- Fix: the *User: All Documents* group no longer replaces its implied groups with *Team Manager*; it only adds *Team Manager* to them. On existing databases, the update restores the standard implied group *User: Own Documents Only*.
- Fix: the *Personal Partners* access now lets a salesperson see the contacts they follow. It used to compare follower subscription ids with the partner id of the user. The update also corrects the customized copies of this access.

## 20.0.1.0.5 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.1.0.4 (2026-10-22)

- Listed on Odoo Apps as *Sale Team Access Control* (was *Sale Team Access*). The technical name `deltatech_sale_team` does not change.

## 20.0.1.0.3 (2026-10-02)

- Migration to 20.0: the record rules are now `ir.access` records in `security/ir.access.csv`.
  The team, personal and "all" rules on invoices, orders, order lines and the sales analysis
  are permissions with the operations previously granted by the access rights. "Own Sales
  Teams" and "Personal Partners" are restrictions that apply only to team managers (without
  "All Documents") and to salesmen (without "Administrator"), respectively, as in 19.0.
- New tests for the team-based access.

## 19.0.1.0.3 (2026-09-29)

- Own module icon, instead of the generic gears it had.
