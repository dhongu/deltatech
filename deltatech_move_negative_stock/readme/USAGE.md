1. A location ends up with negative stock, for example after sales from the showroom. In
   *Inventory > Operations > Adjustments > Physical Inventory*, the **On Hand** column shows the
   negative quantities of the showroom and the stock available in the warehouse.

![Physical Inventory with negative quantities on WH/Showroom and stock on WH/Stoc; the On Hand column is highlighted](static/description/en/02_stoc_negativ.png)

2. Create an internal transfer (*Inventory > Operations > Transfers > Internal*), with the
   location to take the goods from as **Source Location** and the location to refill as
   **Destination Location**. While the transfer is in **Draft**, the **Get negative products**
   button is shown.

![Draft internal transfer from WH/Stoc to WH/Showroom, with the Get negative products button highlighted](static/description/en/03_transfer_ciorna.png)

3. Click **Get negative products**. A line is added for every product with negative stock in the
   destination location, with the **Demand** that brings it back to zero, taken from the source
   location. Adjust the lines if needed, then mark the transfer as to do and validate it as usual.

![Internal transfer with one line per negative product: 3 lamps, 2 chairs and 12 carpet tiles](static/description/en/04_linii_adaugate.png)

Each click adds the lines again, so click once per transfer. The button looks at the
destination location itself, not at its sub-locations.

4. Once a day, the **Send negative stock** scheduled action emails the manager of each internal
   location that has negative stock, in the location or its sub-locations. The subject is
   *"Negative stock for location WH/Showroom"*, with one line per product: reference, name,
   negative quantity and unit of measure. Locations without a manager, or without negative stock,
   get no email.

![Daily email to the location manager listing the products with negative stock in WH/Showroom](static/description/en/05_email_stoc_negativ.png)
