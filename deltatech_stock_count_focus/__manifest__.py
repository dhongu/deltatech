# ©  Terrabit
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
{
    "name": "Stock Count Focus",
    "category": "Stock",
    "summary": "Enter/Tab in Physical Inventory moves to the Counted cell of the next line",
    "version": "19.0.1.0.0",
    "license": "OPL-1",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "depends": ["stock"],
    "assets": {
        "web.assets_backend": [
            "deltatech_stock_count_focus/static/src/js/*.esm.js",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "consultant_sheet": "simple",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
