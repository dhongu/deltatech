The module calculates the minimum and the maximum of the reordering rules from the capacity of the shelves. You need the *Inventory / Administrator* access right and the **Storage Locations** setting. This setting also opens the storage categories, for a capacity per product.

A shelf belongs to the products in stock on it and to those that a putaway rule sends directly to it.

**Step 1 — Set the capacity of the shelves**

1. Go to **Inventory > Configuration > Locations** and open a shelf.
2. If the shelf holds one product, fill in **Max products (leaf)**.

![Location Raft A1 with Max products (leaf) set to 40 and highlighted](static/description/en/01_locatie_capacitate.png)

3. If the shelf holds several products, open its storage category.
4. In the **Capacity by Product** tab, enter the quantity of each product.
5. Select this category in the **Storage Category** field of the shelf.

![Storage category that allows mixed products, with a capacity of 60 and 30 for its two products](static/description/en/02_categorie_stocare.png)

If a shelf has both capacities, the module uses the smaller one.

**Step 2 — Preview the rules**

1. Go to **Inventory > Configuration > Warehouses** and open the warehouse.
2. Click **Rules from Capacity**.

![Warehouse form with the Rules from Capacity button highlighted at the top](static/description/en/03_depozit_buton.png)

3. Enter **Minimum (% of the maximum)**. The default value is 25%.
4. If you do not want to use the rules with minimum and maximum 0, clear **Take over the empty rules**.
5. Read the **Operation** column. It tells you what happens to each rule.

**Update the shelves** means that the quantities stay the same, but the product is now on other shelves. Apply it, so that the product keeps its rule when it runs out of stock.

![Rules from Capacity dialog with the minimum at 25%: one new rule, one taken over, one updated, one archived and one made by hand](static/description/en/04_previzualizare.png)

The dialog can cut off a long operation name. The picture shows a wider dialog.

For a **Made by hand** line, the new quantities are for information only. Odoo does not change that rule.

**Step 3 — Apply the rules**

1. Click **Apply**.

Odoo calculates the values again and opens the rules made from capacity. New rules get the route and the trigger set for *Auto Reorder Rules*. Existing rules keep their own.

![List of three rules with From Capacity ticked and their minimum and maximum](static/description/en/05_reguli_din_capacitate.png)

To see the **From Capacity** column, select it in the list options.

**Keep a quantity entered by hand**

1. Open the rule.
2. Clear **From Capacity**.
3. Enter the quantities and save.

The action does not change this rule again, unless its minimum and maximum are 0 and **Take over the empty rules** is
ticked.

![Reordering rule with minimum 20, maximum 80, From Capacity ticked and two capacity locations](static/description/en/06_regula_din_capacitate.png)

If you archive a rule made from capacity, the next run restores it when the product still has a capacity. Clear **From Capacity** before you archive it.
