# ©  2015-2020 Deltatech
# See README.rst file on addons root folder for license details
{
    "name": "Transfer Product to Product",
    "summary": "Helps to transfer x quantity of product A and replace it with product B",
    "version": "19.0.0.0.7",
    "author": "Terrabit, Voicu Stefan",
    "license": "OPL-1",
    "website": "https://www.terrabit.ro",
    "category": "Inventory",
    "depends": ["product", "stock"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/transfer_product_to_product_view.xml",
        "views/stock_picking_view.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "development_status": "Beta",
    "maintainers": ["dhongu", "VoicuStefan2001"],
    "consultant_sheet": "full",
}
