## 20.0.1.0.7 (2026-12-08)

- Redrawn module icon: new side-view car (hood, trunk, two windows, headlight, wheels with rims); colour and accent unchanged.

## 20.0.1.0.6 (2026-12-08)

- The fuel log menu is named "Fuel Logs" ("Alimentări combustibil"), without "Vehicles":
  the menu is already in the Fleet app.

## 20.0.1.0.5 (2026-12-08)

- Map sheet form: the number is shown as the title, like on the sale and purchase orders, without
  the "Map Sheet" label in front of it.

## 20.0.1.0.4 (2026-12-08)

- Map sheet printout: the end column shows "End date", "Odometer end" and
  "Reservoir level end" (it repeated the start labels next to the end
  values), "Date" instead of "Data", and the two header columns sit side by
  side again (Bootstrap 5 classes instead of the Bootstrap 3 ones).
- Forward-port of the 19.0 fixes (19.0.1.0.3, 19.0.1.0.5, 19.0.1.0.6):
  - the normal consumption of a route log follows its distance and vehicle;
  - opening a map sheet no longer creates odometer readings;
  - the reservoir level includes fuel and route logs not yet saved;
  - changing the vehicle of a map sheet moves its lines and odometer
    readings to the new vehicle;
  - moving the start of a map sheet moves its draft routes by that change
    only;
  - a route log without a begin date no longer crashes on the week day;
    default dates work for users without a time zone;
  - the cost per km report sees the changes made in the same transaction;
  - the map sheet totals are recomputed when an existing route or fuel log
    is edited (#3680);
  - `fleet.reservoir.level` checks read access to the vehicle (#3681).
  The distinct cost report ids (#3682) are already given by the standard
  Odoo 20 query.
- Tests for map sheets, fuel logs, vehicles, odometer readings and the
  distance report; the tests of #3680-#3682 are now run.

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
