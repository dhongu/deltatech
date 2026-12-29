## Capacities

1. Go to **Inventory > Configuration > Locations** and open a shelf.
2. For a shelf dedicated to one product, fill in **Max products (leaf)**.
3. For a shelf with several products, choose a **Storage Category** and enter the capacity of each product in its **Capacity by Product** tab.

A shelf belongs to the products in stock on it and to those sent directly to it by a putaway rule.

## Rules from capacity

1. Go to **Inventory > Configuration > Warehouses**, open the warehouse and click **Rules from Capacity**.
2. Enter the minimum as a percentage of the maximum.
3. Leave **Take over the empty rules** ticked to also use the rules with minimum and maximum 0.
4. Check the list and click **Apply**. The rules made from capacity are opened.

The new rules get the route and the trigger set for *Auto Reorder Rules*. The existing ones keep their own.

## Keeping a quantity entered by hand

Open the rule, or show the **From Capacity** column in the list, and untick **From Capacity**. From then on the action no longer changes the rule.

If you archive a rule made from capacity by hand, the next run restores it. Untick **From Capacity** before you archive it.
