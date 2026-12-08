## 20.0.1.0.3 (2026-12-08)

- Complete Romanian translation: map sheets, fuel logs, fuel cards,
  routes, locations, vehicle fields and the map sheet report.

## 20.0.1.0.2 (2026-10-22)

- Listed on Odoo Apps as *Fleet Map Sheets & Fuel* (was *Fleet Routes and Map Sheets*). The technical name `deltatech_fleet` does not change.

## 20.0.1.0.1 (2026-10-09)

- New module icon (yellow car, flat Terrabit style).

## 20.0.1.0.0 (2026-10-08)

- Migration to 20.0: access rights in `security/ir.access.csv`, icons
  without Font Awesome, `zoneinfo` instead of `pytz`, `date_from` instead
  of the removed `date` of the vehicle services (fuel log order and
  odometer, map sheet report).
- The cost analysis uses the standard query: Odoo 20 groups the service
  and contract costs by service type (`service_type`), which replaces the
  module's own SQL view and its `cost_type_id` column.
- The company fields of the vehicle (ownership, contract, utilized by)
  offer only companies, not their contacts (`is_company` is computed from
  the VAT in 20.0).

## 19.0.1.0.0 (2026-10-08)

- Migration to 19.0: `models.Constraint` instead of `_sql_constraints`,
  `SQL()` builder for the raw queries and the cost report view,
  `_read_group` in the cost per kilometre report, `self.env._()`
  translations, company check on map sheets.

## 18.0.1.0.0 (2026-10-08)

- Migration to 18.0: `list` views, `<chatter/>`, kanban `card` template,
  `aggregator` instead of `group_operator`.
- The vehicle category (M1, N1, O1...) is now `vehicle_category_id`. The
  module used to replace the standard `category_id` of the vehicle (model
  category) with a different comodel, which broke the install on databases
  with vehicles. A migration script moves the existing values and restores
  the standard category from the vehicle model.
- The map sheet sequence gets its `fleet.map.sheet` code, so map sheets are
  numbered again instead of named "/"; a duplicated map sheet no longer fails.
- The cost report view includes the standard `vehicle_type` column.
- Access rights without a group are now given to the Fleet user group.
- Description rewritten.
