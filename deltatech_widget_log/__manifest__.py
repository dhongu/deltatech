{
    "images": ["static/description/main_screenshot.png"],
    "name": "Log Widget",
    "version": "20.0.1.1.2",
    "category": "Web",
    "summary": "Field widget that shows a structured message log: level icons, colors, "
    "highlighted document numbers, links, filters and collapsible details",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "LGPL-3",
    "maintainers": ["dhongu"],
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_log/static/src/css/log_field.css",
            "deltatech_widget_log/static/src/js/log_field.esm.js",
            "deltatech_widget_log/static/src/xml/log_field.xml",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_log/static/tests/log_field.test.js",
        ],
    },
    "development_status": "Mature",
}
