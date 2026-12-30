# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Stock Channels",
    "summary": "Reserve each sales channel from its own locations, protect the stock of a shop or a marketplace, "
    "show the free stock of the channel on quotations and lock the reservations",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Inventory/Inventory",
    "depends": ["sale_stock"],
    "data": [
        "security/stock_channel_security.xml",
        "security/ir.model.access.csv",
        "views/stock_channel_views.xml",
        "views/crm_team_views.xml",
        "views/res_partner_views.xml",
        "views/sale_order_views.xml",
        "views/stock_picking_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["VoicuStefan2001"],
}
