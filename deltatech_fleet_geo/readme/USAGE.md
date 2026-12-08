Locations and routes can be opened only by users with the **Fleet: Administrator** role.

1. Create the locations in **Fleet → Fleet → Master data → Locations** (the list is edited in
   place and does not show coordinates). To enter the coordinates, open a route that uses the
   location (**Fleet → Fleet → Master data → Routes**) and click the **Internal link** arrow next to **From** or
   **To**. In the location form, after **Type**, enter the **Latitude** and **Longitude** in decimal
   degrees (WGS84), with up to 6 decimals, and save.

   ![Location form with Latitude and Longitude highlighted](static/description/en/01_coordonate_locatie.png)

2. On the route form, under **From** and **To** the
   route shows **Latitude from**, **Longitude from**, **Latitude to** and **Longitude to**, read-only,
   taken from the chosen locations. To change them, edit the location. A reverse route created with
   **(create)** gets the coordinates swapped automatically.

   ![Route form with the From and To locations and their coordinates highlighted](static/description/en/02_coordonate_traseu.png)

Known limitations:

- The **Get location** button on the vehicle form does nothing yet; it is an extension point for a
  GPS integration.
- The **Radius** of a location and the coordinates of vehicle location entries are stored but not
  shown on screen; fill them in by import or through an integration.
- GPS connectors return the positions of a vehicle through `fleet.vehicle._gps_positions(date_from,
  date_to)`; without a connector it returns an empty list.
