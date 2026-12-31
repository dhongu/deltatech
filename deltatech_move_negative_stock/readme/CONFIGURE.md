1. Optionally, create an internal operation type for the replenishment, in
   *Inventory > Configuration > Operations Types*, with the warehouse stock as **Source
   Location** and the location to refill (for example a showroom) as **Destination
   Location**. The transfers then open with the right locations already set.

![To Showroom operation type with WH/Stoc as Source Location and WH/Showroom as Destination Location](static/description/en/00_tip_operatie_reaprovizionare.png)

2. For the daily email, open *Inventory > Configuration > Locations*, choose an internal
   location and set its **Manager**. Locations without a manager are skipped.

![Showroom location with the Manager field filled in](static/description/en/01_locatie_responsabil.png)

3. The **Send negative stock** scheduled action runs once a day. Its frequency can be changed among the
   scheduled actions, under *Settings > Technical* (developer mode).
