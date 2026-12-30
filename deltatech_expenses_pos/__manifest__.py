# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "POS Expenses and Cash Advances",
    "summary": "Pay small expenses and employee advances (542) from the POS cash drawer, with the receipt attached",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Accounting & Finance",
    "depends": ["deltatech_expenses", "point_of_sale"],
    "data": [
        "security/ir.model.access.csv",
        "security/security.xml",
        "views/expenses_pos_category_views.xml",
        "views/expenses_deduction_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "deltatech_expenses_pos/static/src/**/*",
        ],
        "web.assets_unit_tests": [
            "deltatech_expenses_pos/static/tests/unit/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["VoicuStefan2001"],
}
