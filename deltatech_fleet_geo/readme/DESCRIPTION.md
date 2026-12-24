Fleet locations and routes have no geographic position, so they cannot be matched to a map or a tracking system. This module adds latitude and longitude to them as plain stored numbers, and keeps the current position of each vehicle when a GPS connector provides it.

- **Location coordinates**: The form and the list of locations show *Latitude* and *Longitude* after the *Type* field.
- **Route coordinates**: The route form shows *Latitude from*, *Longitude from*, *Latitude to* and *Longitude to* next to the *From* and *To* locations. They are read from those locations and cannot be edited on the route, so a corrected location updates every route that uses it.
- **Vehicle positions**: *Vehicle Location* entries have a latitude, a longitude and a speed.
- **Get location button**: The *Get location* button on the vehicle form asks the installed GPS connectors for the current position and keeps it in *Vehicle Location*, one row per vehicle. Without a connector, it only shows a message.
- **Radius**: A radius (default 1.0) is stored on locations, but no form or list shows it.

The module depends on *Fleet Map Sheets & Fuel* (`deltatech_fleet`) and adds no menus, settings or access rights. It draws no map and looks up no addresses. The positions come only from a separate GPS connector module.
