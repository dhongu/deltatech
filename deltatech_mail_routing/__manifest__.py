# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Mail Routing",
    "summary": "Keep the incoming emails without a destination, assign them to a record and move messages between records",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Productivity/Discuss",
    "depends": ["mail"],
    "data": [
        "security/mail_routing_security.xml",
        "security/ir.model.access.csv",
        "data/ir_config_parameter.xml",
        "wizard/mail_unassigned_assign_views.xml",
        "wizard/mail_message_move_views.xml",
        "views/mail_unassigned_views.xml",
        "views/mail_message_views.xml",
        "views/res_config_settings_views.xml",
        "views/menus.xml",
    ],
    "assets": {
        "web.assets_backend": ["deltatech_mail_routing/static/src/**/*"],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
