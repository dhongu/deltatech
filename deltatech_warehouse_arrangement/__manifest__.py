# ©  2024 Terrabit
#              Dan Stoica <danila(@)terrabit(.)ro
# See README.rst file on addons root folder for license details
{
    "name": "Warehouse Arrangement",
    "category": "Stock",
    "summary": "Manages warehouse locations, parallel to standard Odoo locations",
    "version": "19.0.0.1.10",
    "author": "Terrabit, Dan Stoica",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "maintainers": ["dhongu", "danila12"],
    "consultant_sheet": "full",
    "depends": [
        "stock",
        "barcodes",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/warehouse_location.xml",
        "views/product_template.xml",
        "views/stock_lot.xml",
        "views/stock_quant.xml",
        "views/warehouse_location_report.xml",
        "wizard/lot_set_location.xml",
    ],
    "development_status": "Beta",
    "installable": True,
    "images": ["static/description/main_screenshot.png"],
}
