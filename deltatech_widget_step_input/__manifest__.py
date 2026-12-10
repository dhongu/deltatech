# © 2026 Terrabit
# See README.rst file on addons root folder for license details
{
    "name": "Step Input Field",
    "summary": "Integer and float fields with large - / + buttons, bounds and units, for forms and lists",
    "version": "20.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "price": 12.00,
    "currency": "EUR",
    "category": "Web",
    "depends": ["web", "web_tour", "bus"],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_step_input/static/src/scss/step_input_field.scss",
            "deltatech_widget_step_input/static/src/js/step_input_field.esm.js",
            "deltatech_widget_step_input/static/src/xml/step_input_field.xml",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_step_input/static/tests/step_input_field.test.js",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "consultant_sheet": "full",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
