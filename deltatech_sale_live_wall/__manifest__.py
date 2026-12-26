# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Sales Live Wall",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "license": "OPL-1",
    "price": 40.00,
    "currency": "EUR",
    "consultant_sheet": "full",
    "website": "https://www.terrabit.ro",
    "summary": "Office TV screen for sales: live figures, salesperson leaderboard, confetti at every confirmed order",
    "category": "Sales/Sales",
    "depends": ["sale", "web_tour"],
    "data": [
        "views/live_wall_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "deltatech_sale_live_wall/static/src/**/*",
        ],
        "web.assets_tests": [
            "deltatech_sale_live_wall/static/tests/tours/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["VoicuStefan2001"],
}
