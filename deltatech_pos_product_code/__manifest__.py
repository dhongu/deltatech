# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "POS Product Code",
    "summary": "Product code on the POS cards and lines, search by packaging barcode and vendor code",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Sales/Point of Sale",
    "depends": ["point_of_sale"],
    "data": ["views/res_config_settings_views.xml"],
    "assets": {
        "point_of_sale._assets_pos": [
            "deltatech_pos_product_code/static/src/**/*",
        ],
        "web.assets_unit_tests": [
            "deltatech_pos_product_code/static/tests/unit/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
