# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Purchase Order Amount in Words (Odoo Online)",
    "summary": "Total amount in words on purchase orders",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Supply Chain/Purchase",
    "depends": ["purchase"],
    "data": [
        "data/ir_model_fields.xml",
        "views/report_templates.xml",
        "views/res_config_settings_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
