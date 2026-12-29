# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Reordering Rules from Location Capacity",
    "summary": "Set the minimum and maximum of the reordering rules from the capacity of the product's shelves",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Inventory/Inventory",
    "depends": ["deltatech_auto_reorder_rule", "deltatech_putaway_strategy"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/stock_capacity_rule_wizard_views.xml",
        "views/stock_warehouse_views.xml",
        "views/stock_orderpoint_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "auto_install": True,
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
