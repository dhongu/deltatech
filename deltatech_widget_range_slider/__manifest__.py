# © 2026 Terrabit
# See README.rst file on addons root folder for license details
{
    "name": "Range Slider Field",
    "summary": "Two-handle slider for a from-to interval of integer or float fields, in forms and lists",
    "version": "19.0.1.1.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "price": 15.00,
    "currency": "EUR",
    "category": "Web",
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_range_slider/static/src/scss/range_slider_field.scss",
            "deltatech_widget_range_slider/static/src/js/range_slider_field.esm.js",
            "deltatech_widget_range_slider/static/src/xml/range_slider_field.xml",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_range_slider/static/tests/range_slider_field.test.js",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "consultant_sheet": "full",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
