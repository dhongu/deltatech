## Warehouse configuration

Go to **Inventory > Configuration > Warehouses**, open the warehouse form, and look for the **Generate Reorder Rules** checkbox (added by this module in the replenishment section). Enable it on every warehouse for which rules should be created automatically. It is enabled by default on new warehouses.

![Warehouse form, Resupply section: under Buy to Resupply, the Generate Reorder Rules checkbox is ticked and highlighted (1)](static/description/en/01_depozit_generare_reguli.png)

## Route configuration

Go to **Inventory > Configuration > Routes**, open the route you want to use for auto-created rules, and enable the **Use This for Auto Rules** flag. Only one route should have this flag active at a time; if none is set, rules are created without a route.

![Route Buy: under Applicable On, Warehouses and Use This for Auto Rules (highlighted, 1) are ticked; below, the Buy rules to WH/Stock and CJ/Stock](static/description/en/02_ruta_reguli_automate.png)

## Disabling automatic creation on product save

By default, a reorder rule is created every time a new storable product is saved. To disable this behaviour without uninstalling the module, go to **Settings > Technical > System Parameters** and set:

- **Key**: `deltatech_auto_reorder_rule.dont_auto_create_rule`
- **Value**: `True`

When this parameter is set, rules are no longer created on product creation but can still be generated manually via the server actions on the Products list or form.

## Automatic trigger for the generated rules

The generated rules have the trigger **Manual**: the products appear in **Inventory > Operations > Replenishment**, where they are ordered by hand. To let the scheduler order them by itself, go to **Settings > Technical > System Parameters** and set:

- **Key**: `deltatech_auto_reorder_rule.use_auto_instead_of_manual_rules`
- **Value**: `True`

From then on the rules created on product save and by the *Create rule* action have the trigger **Automatic**. Rules that already exist keep their trigger; the Rules Wizard uses the trigger chosen in it.
