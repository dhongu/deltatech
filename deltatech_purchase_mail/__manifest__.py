# © 2025 Deltatech
# See README.rst file on addons root folder for license details

{
    "images": ["static/description/main_screenshot.png"],
    "name": "Purchase Orders Bulk Email with XLSX",
    "summary": "Send several purchase orders of the same vendor in one email, with an XLSX summary and the PDFs",
    "version": "20.0.1.1.8",
    "author": "Terrabit, Dorin Hongu",
    "license": "LGPL-3",
    "consultant_sheet": "simple",
    "category": "Purchases",
    "website": "https://www.terrabit.ro",
    "depends": ["purchase", "mail"],
    "data": [
        "security/ir.access.csv",
        "data/mail_template.xml",
        "views/purchase_order_actions.xml",
    ],
    "development_status": "Production/Stable",
}
