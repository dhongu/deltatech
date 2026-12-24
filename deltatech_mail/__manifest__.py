# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

{
    "name": "Mail Substitution",
    "summary": "Filter outgoing emails and redirect them to another address per model",
    "version": "19.0.1.0.10",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "category": "Productivity/Discuss",
    "depends": ["mail"],
    "license": "OPL-1",
    "consultant_sheet": "full",
    "data": [
        "security/ir.model.access.csv",
        "views/mail_substitution_view.xml",
        "views/mail_body_substitution_view.xml",
        "views/res_config_settings_view.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Production/Stable",
    "maintainers": ["dhongu"],
}
