# ©  2026 Terrabit
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

{
    "images": ["static/description/main_screenshot.png"],
    "name": "Sale Order Line Images",
    "version": "20.0.1.1.0",
    "author": "Terrabit, Dorin Hongu",
    "license": "OPL-1",
    "consultant_sheet": "simple",
    "website": "https://www.terrabit.ro",
    "summary": "Product image on the lines of the quotation and sale order, on the form, in the PDF and on the portal",
    "category": "Sales",
    "depends": ["sale"],
    "data": [
        "views/res_config_view.xml",
        "views/sale_order_report.xml",
        "views/sale_order_view.xml",
        "views/sale_portal_templates.xml",
    ],
    "development_status": "Production/Stable",
    "maintainers": ["dhongu"],
}
