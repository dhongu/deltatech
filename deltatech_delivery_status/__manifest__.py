# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details
{
    "name": "Delivery Status",
    "summary": "Carrier status on picking",
    "version": "20.0.2.4.2",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "support": "support@terrabit.ro",
    "category": "Warehouse",
    "depends": ["delivery", "stock", "sales_team", "stock_delivery", "payment", "deltatech_picking_postponed"],
    "data": [
        "views/stock_picking_view.xml",
        "views/sale_view.xml",
        "views/sale_team_view.xml",
        "views/payment_provider_view.xml",
    ],
    "license": "OPL-1",
    "consultant_sheet": "full",
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Mature",
    "maintainers": ["dhongu"],
}
