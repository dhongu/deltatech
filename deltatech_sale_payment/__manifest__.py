# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

{
    "name": "Sale Payment",
    "summary": "Payment button in sale order",
    "version": "19.0.1.3.10",
    "category": "Sales",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "depends": ["sale", "payment", "account_payment"],
    "license": "LGPL-3",
    "consultant_sheet": "full",
    "data": [
        "views/sale_view.xml",
        "wizard/sale_confirm_payment_view.xml",
        "security/ir.model.access.csv",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Production/Stable",
    "maintainers": ["dhongu"],
}
