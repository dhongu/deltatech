# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Invoice Line Images",
    "summary": "Product image on the lines of invoices, credit notes and vendor bills, on the form, in the PDF and on the portal",
    "version": "20.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Accounting/Accounting",
    "depends": ["account"],
    "data": [
        "data/ir_model_fields.xml",
        "views/account_views.xml",
        "views/report_templates.xml",
        "views/res_config_settings_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
