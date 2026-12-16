## 20.0.1.0.9 (2026-12-11)

- Picking Analysis report uses the processed quantity (converted into the
  product unit) instead of the demand, for quantity, weight and unit price
  (STOCKREPORT-001, ported from 19.0).
- Outgoing amounts are negative, like outgoing quantities (STOCKREPORT-002,
  ported from 19.0). Until now 20.0 showed them as positive values.
- Groups with zero quantity no longer raise a division by zero
  (STOCKREPORT-004, ported from 19.0).

## 20.0.1.0.8 (2026-11-11)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.

## 20.0.1.0.7 (2026-10-22)

- Listed on Odoo Apps as *Stock Picking Report* (was *Stock Reports*). The technical name `deltatech_stock_report` does not change.

## 20.0.1.0.6 (2026-10-10)

- Fix STOCKREPORT-003: the *Stock picking report* (SQL view) selected the transfers of every company and had no company restriction, so a stock manager restricted to one company could read quantities, values and partners of other companies. A global restriction `[('company_id', 'in', company_ids)]` is added in `security/ir.access.csv`.

## 20.0.1.0.5 (2026-09-29)

- Own module icon, instead of the generic gears it had.
