# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

{
    "name": "SMS on Sale Order Confirmation",
    "summary": "send SMS at sale order confirmation",
    "version": "19.0.1.0.9",
    "author": "Terrabit, Dorin Hongu, Dan Stoica",
    "website": "https://www.terrabit.ro",
    "category": "Hidden",
    "depends": ["sale", "sales_team", "sms"],
    "license": "LGPL-3",
    "data": [
        "data/sms_data.xml",
        "views/res_config_settings_views.xml",
        "security/ir.model.access.csv",
        "security/sms_security.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "development_status": "Mature",
    "maintainers": ["dhongu", "VoicuStefan2001"],
    "consultant_sheet": "full",
}
