## 20.0.1.1.1 (2026-12-17)

- Apps Store page: a fuller description (what the module does, the problem it solves, its main functions, dependencies and limits). No change in behavior.
- The Apps Store banner no longer lists the radius: no form or list shows it.

## 20.0.1.1.0 (2026-12-08)

- New method `fleet.vehicle._gps_positions(date_from, date_to)`: the GPS connectors return the
  positions of a vehicle through it, so that maps do not depend on one GPS provider. Without a
  connector it returns an empty list.
- The *Get location* button of the vehicle now works: it asks the GPS connectors for the current
  position (new hook `fleet.vehicle._gps_current_positions`) and keeps it in *Vehicle Location*, one
  row per vehicle, with the coordinates and the speed. The lists of locations and vehicle locations
  show the coordinates.

## 20.0.1.0.1 (2026-10-22)

- Listed on Odoo Apps as *Fleet Geo Coordinates* (was *Fleet Routes Geolocation*), with the same title on the Apps banner.
  The technical name `deltatech_fleet_geo` does not change.

## 20.0.1.0.0 (2026-10-08)

- Migration to 20.0.

## 19.0.1.0.0 (2026-10-08)

- Migration to 19.0.

## 18.0.1.0.0 (2026-10-08)

- Migration to 18.0.
- Description rewritten.
- Own module icon.
