# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "images": ["static/description/main_screenshot.png"],
    "name": "Price Change Labels",
    "summary": "Queue of shelf labels to reprint for each store and labels of the price change document",
    "version": "20.0.1.1.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "category": "Sales",
    "depends": ["deltatech_price_change", "deltatech_product_labels"],
    "license": "OPL-1",
    "consultant_sheet": "simple",
    "data": [
        "security/ir.access.csv",
        "views/product_price_change_view.xml",
        "views/report_shelf_label.xml",
        "views/product_label_views.xml",
        "views/product_product_label_view.xml",
        "data/ir_cron.xml",
    ],
    "auto_install": True,
    "installable": True,
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
