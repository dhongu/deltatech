# ©  2015-2018 Deltatech
# See README.rst file on addons root folder for license details
{
    "name": "Picking Split",
    "summary": "Split a transfer into a backorder manually, line by line",
    "version": "19.0.1.0.6",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "category": "Warehouse",
    "depends": ["stock"],
    "license": "LGPL-3",
    "data": [
        "wizard/stock_picking_manual_backorder_view.xml",
        "security/ir.model.access.csv",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
    "consultant_sheet": "full",
}
