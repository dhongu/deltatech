# ©  2023-now Terrabit
#              Dan Stoica <danila(@)terrabit(.)ro
# See README.rst file on addons root folder for license details

{
    "name": "Product Warranty",
    "summary": "Warranty period on products, printed on the sales order and on a warranty certificate of the invoice",
    "version": "20.0.1.1.0",
    "author": "Terrabit, Dorin Hongu, Dan Stoica",
    "website": "https://www.terrabit.ro",
    "category": "Sales",
    "depends": ["sale"],
    "license": "OPL-1",
    "data": [
        "views/sale_order.xml",
        "views/product_template.xml",
        "report/warranty_certificate.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["dhongu", "danila12"],
}
