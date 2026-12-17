1. Enable **Inventory > Configuration > Settings > Storage Locations**; without it the **Putaway Rules** menu and the sub-locations are not available.
2. Create the internal sub-locations of your stock (**Inventory > Configuration > Locations**).
3. Optionally, in developer mode, go to **Settings > Technical > System Parameters** and set the key `stock.removal_priority.default` to an integer: the priority of the locations without a matching putaway rule (default: 999). Changing it recalculates the affected quants.
