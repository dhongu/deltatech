## Automatic rule creation

After the module is installed and configured (see CONFIGURE), every new storable product saved in the system will have a reorder rule created automatically for each warehouse that has **Generate Reorder Rules** enabled. No manual action is required. In the Inventory app, **Track Inventory** is ticked by default on new *Goods* products.

![Saved product Bandă de mascare 48 mm, type Goods, with Track Inventory on (1); the Reorder Rules smart button shows 2 (2)](static/description/en/03_produs_nou_stocabil.png)

Click the **Reorder Rules** smart button to see one rule on the stock location of each enabled warehouse.

![Reordering Rules of product BM-48: two rows, on CJ/Stock and WH/Stock, both with route Buy, trigger Manual, Min 0 and Max 0; the Location, Trigger, Min, Max and Route columns are highlighted](static/description/en/04_reguli_produs_nou.png)

## Bulk creation for existing products

1. Go to **Inventory > Products > Products** (or **Sales > Products > Products**).
2. Select one or more products in the list view.
3. Open the **Action** menu and click **Create rule**.
4. The system creates a reorder rule for each storable variant of the selected products in every enabled warehouse where it has no rule yet (active or archived), using the configured route. Existing rules are kept, so a warehouse enabled later gets its rules and nothing is duplicated.

![Products list with Trafalet 25 cm and Vopsea lavabilă albă 15 L selected; the Actions menu is open and Create rule is highlighted (1)](static/description/en/05_lista_produse_creeaza_regula.png)

## Creating rules with custom quantities (wizard)

1. Open a product form (**Inventory > Products > Products**, then click on a product).
2. Open the **Action** menu (gear icon) at the top of the form and click **Open Rules Wizard**.
3. In the dialog that opens, fill in:
   - **Minimum Quantity** — the quantity level that triggers replenishment.
   - **Maximum Quantity** — the quantity to replenish up to.
   - **Trigger** — choose *Automatic* (scheduler-driven) or *Manual*.
   - **Stock Locations** — select one or more internal locations for which to create rules.
4. Click **Create Rules**. A separate `stock.warehouse.orderpoint` record is created for each storable product variant and each selected location; non-stocked variants are skipped. Each rule gets the company of its location and the auto-rule route of that company (or a route without company).

![Order Rules Details dialog over the product form: Minimum Quantity 20.00 (1), Maximum Quantity 60.00 (2), Trigger Manual, Stock Locations WH/Stock/Raft A (3) and the Create Rules button (4)](static/description/en/06_asistent_reguli.png)

## Reviewing created rules

Go to **Inventory > Operations > Replenishment** to view and manage all reorder rules, including the ones created automatically by this module. The screen opens with the **To Reorder** filter, which hides rules with nothing to order, such as the automatic ones (Min/Max 0): remove it from the search bar. The **Route** and **Trigger** columns can be shown from the ⚙ icon at the right of the list header. Then fill in the real minimum and maximum quantities directly in the list.

![Replenishment without filters: seven rules, one on CJ/Stock and one on WH/Stock for each product, all with route Buy, Manual, Min 0 and Max 0, plus the wizard rule on WH/Stock/Raft A with Min 20.00 and Max 60.00; the Location, Min, Max and Route columns are highlighted](static/description/en/07_reaprovizionare.png)
