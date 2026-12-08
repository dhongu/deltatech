Locations and routes can be opened only by users with the **Fleet: Administrator** role.

1. Go to **Fleet → Fleet → Master data → Locations**. The list is edited in place: after **Type**
   it shows the **Latitude** and **Longitude** columns. Click **New**, enter the location name and
   type, then the coordinates in decimal degrees (WGS84), with up to 6 decimals, and save the row.

   ![Locations list with the Latitude and Longitude columns highlighted](static/description/en/01_coordonate_locatie.png)

2. On the route form (**Fleet → Fleet → Master data → Routes**), under **From** and **To** the
   route shows **Latitude from**, **Longitude from**, **Latitude to** and **Longitude to**, read-only,
   taken from the chosen locations. To change them, edit the location. A reverse route created with
   **(create)** gets the coordinates swapped automatically.

   ![Route form with the From and To locations and their coordinates highlighted](static/description/en/02_coordonate_traseu.png)

3. On a vehicle (**Fleet → Fleet → Vehicles**), click **Get location**. The module asks the
   installed GPS connectors for the current position of the vehicle. When no connector tracks the
   vehicle, a warning says that no GPS connector gave a position and nothing is written.

   ![Vehicle form with the Get location button and the warning shown without a GPS connector](static/description/en/03_preia_locatia_fara_conector.png)

4. When a connector gives the position, it is kept in **Fleet → Fleet → Vehicle Location**, one row
   per vehicle, with the date, **Latitude**, **Longitude** and **Speed (km/h)**. Clicking **Get
   location** again updates the same row.

   ![Vehicle Location list with the position and speed of a vehicle highlighted](static/description/en/04_locatii_vehicule.png)

Notes:

- The module does not talk to any GPS platform by itself: the position comes from a GPS connector
  installed separately.
- The **Radius** of a location is stored but not shown on screen; fill it in by import or through
  an integration.
- GPS connectors answer through `fleet.vehicle._gps_current_positions()` (current position) and
  `fleet.vehicle._gps_positions(date_from, date_to)` (positions in an interval); without a connector
  both return an empty result.
