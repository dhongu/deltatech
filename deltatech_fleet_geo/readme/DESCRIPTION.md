Fleet locations and routes have no geographic position, so they cannot be matched to a map or a tracking system. This module adds latitude and longitude to them as plain stored numbers, and gives the GPS connectors one place to report where the vehicles are.

- **Location coordinates**: The location form shows *Latitude* and *Longitude* after the *Type* field, with six decimals each; the location list shows them as optional columns.
- **Route coordinates**: The route form shows *Latitude from*, *Longitude from*, *Latitude to* and *Longitude to* next to the *From* and *To* locations. They are read from those locations and cannot be edited on the route, so a corrected location updates every route that uses it.
- **Vehicle locations**: Latitude, longitude and speed on vehicle location entries, shown in their list and form. A *Radius* (default 1.0) on locations is stored but not shown.
- **Get location button**: The *Get location* button of the vehicle asks the installed GPS connectors for the current position and keeps it in *Vehicle Location*, one row per vehicle. Without a GPS connector it shows a warning and changes nothing.
- **GPS hooks**: `fleet.vehicle._gps_positions(date_from, date_to)` and `fleet.vehicle._gps_current_positions()` let any GPS connector supply the positions of a period and the last position, so maps do not depend on one GPS provider.

The module depends on *Fleet Map Sheets & Fuel* (`deltatech_fleet`) and adds no menus, settings or access rights: locations and routes stay available to fleet administrators, as defined there. It draws no map, looks up no addresses and sends no data to an external service.
