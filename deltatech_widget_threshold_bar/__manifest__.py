{
    "images": ["static/description/main_screenshot.png"],
    "name": "Threshold Bar Widget",
    "version": "19.0.1.0.0",
    "summary": "Progress bar with thresholds and colored zones, for backend fields and portal pages",
    "author": "Terrabit, Voicu Stefan",
    "maintainers": ["VoicuStefan2001"],
    "website": "https://www.terrabit.ro",
    "support": "support@terrabit.ro",
    "category": "Web",
    "license": "LGPL-3",
    "depends": [
        "web",
    ],
    "consultant_sheet": "none",
    "data": [
        "views/threshold_bar_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_threshold_bar/static/src/scss/threshold_bar.scss",
            "deltatech_widget_threshold_bar/static/src/js/threshold_bar_field.esm.js",
            "deltatech_widget_threshold_bar/static/src/xml/threshold_bar_field.xml",
        ],
        "web.assets_frontend": [
            "deltatech_widget_threshold_bar/static/src/scss/threshold_bar.scss",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_threshold_bar/static/tests/threshold_bar_field.test.js",
        ],
    },
    "development_status": "Beta",
    "installable": True,
    "application": False,
}
