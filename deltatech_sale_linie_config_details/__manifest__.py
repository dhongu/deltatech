# ©  2025 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Sale Line Configuration Details",
    "summary": "Structured configuration details (dimensions, parts, images) on sale order lines",
    "version": "19.0.1.1.0",
    "category": "Sales",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "LGPL-3",
    "depends": ["sale"],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_order_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
    "consultant_sheet": "full",
}
