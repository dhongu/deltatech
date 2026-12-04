# ©  2015-2019 Deltatech
# See README.rst file on addons root folder for license details

{
    "name": "Sale Feedback",
    "summary": "Feedback request e-mail with product rating links, a few days after the invoice",
    "version": "19.0.1.0.11",
    "category": "Sales",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "depends": ["sale", "account", "portal_rating", "website_sale"],
    "license": "LGPL-3",
    "data": [
        "data/mail_data.xml",
        "views/account_move_view.xml",
        "data/ir_cron_data.xml",
        "views/res_config_settings_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "consultant_sheet": "simple",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
