## Opening the Map

1. As an inventory administrator, go to *Inventory > Configuration > Locations* (enable
   *Storage Locations* in the Inventory settings if the menu is missing) and open a location, for
   example **WH/Stock**.
2. Click the **Open Map** smart button. The **Map** button on each line of the Locations list
   does the same.

![WH/Stock location form: the highlighted Open Map smart button, next to Putaway Rules and Products; the Capacity group shows Max products (leaf)](static/description/en/01_locatie_buton_harta.png)

The *Configuration* menu is shown only to inventory administrators. Inventory users open the map
of the main *Stock* location at `/deltatech/warehouse_map` and drill down from there, or use a link
to the map of a location (`/deltatech/warehouse_map/location/<id>`).

## Reading the Map

Each child location is a bar, with its own children nested underneath, level by level. Each bar
shows the occupancy percentage on the left and the current quantity on the right. The fill is
green below 60%, yellow from 60% to 90% and red from 90%; a tooltip shows the full location name,
the occupancy and the current / maximum quantity.

![Map of WH/Stock: Zona A at 48% with 24.0 units; Raft A1 yellow at 63% and Raft A2 green at 25%; the cells A1-1 red at 100%, A1-2 yellow at 70%, A1-3 and A2-1 green, A2-2 empty](static/description/en/02_harta_depozit.png)

- Click a location **name** to open the map one level lower; **← Înapoi la Părinte** goes back up.
- Click the **percentage** or the **quantity** of a bar to open *Current Stock*.

## Current Stock of a Location

*Current Stock* lists the stock of the location and of all its sublocations, grouped by product.
When all the stock is stored on the cells, the On Hand total matches the quantity shown on
the bar.

![Current Stock opened from Zona A, grouped by Product: Acrylic primer 5 L 4.00, Paint roller 25 cm 7.00, White emulsion paint 15 L 13.00](static/description/en/03_stoc_curent_locatie.png)

## Products in a Cell

When the selected location has no children, the map lists the products stored in it with their
on-hand quantity.

![Page of the cell WH/Stock/Zona A/Raft A1/A1-1: the product table lists White emulsion paint 15 L with 6.0 and Acrylic primer 5 L with 4.0](static/description/en/04_produse_celula.png)
