# © 2024 Deltatech
# See README.rst file on addons root folder for license details
{
    "images": ["static/description/main_screenshot.png"],
    "name": "Shop Attribute Filters",
    "version": "19.0.0.2.0",
    "category": "Website",
    "summary": "Filter attribute values based on displayed products",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "depends": ["website_sale"],
    "data": [
        "views/res_config_settings_views.xml",
        "views/templates.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "deltatech_website_sale_attribute_filter/static/src/interactions/attribute_filter_state.esm.js",
            "deltatech_website_sale_attribute_filter/static/src/interactions/shop_filter_no_reload.esm.js",
        ],
        "web.assets_tests": [
            "deltatech_website_sale_attribute_filter/static/tests/tours/shop_filter_no_reload.tour.esm.js",
        ],
    },
    "installable": True,
    "development_status": "Beta",
    "maintainers": ["dhongu", "VoicuStefan2001"],
    "consultant_sheet": "full",
}
