# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "POS Variant Available",
    "summary": "Choose which product variants are available in the Point of Sale",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Sales/Point of Sale",
    "depends": ["deltatech_product_variant_ok", "point_of_sale"],
    "data": [
        "views/product_product_views.xml",
    ],
    "auto_install": True,
    "post_init_hook": "post_init_hook",
    "assets": {
        "point_of_sale._assets_pos": [
            "deltatech_pos_variant_ok/static/src/**/*",
        ],
        "web.assets_unit_tests": [
            "deltatech_pos_variant_ok/static/tests/unit/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "none",
    "maintainers": ["VoicuStefan2001"],
}
