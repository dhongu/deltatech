# © 2026 Terrabit
# See README.rst file on addons root folder for license details
{
    "name": "Step Wizard",
    "summary": "Backend wizards as step-by-step assistants: progress bar, Back/Next with checks, summary",
    "version": "20.0.1.0.1",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "price": 29.00,
    "currency": "EUR",
    "category": "Web",
    "depends": ["web", "web_tour", "bus"],
    "data": ["wizard/base_language_export_views.xml"],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_wizard/static/src/scss/step_wizard.scss",
            "deltatech_widget_wizard/static/src/js/step_wizard_notebook.esm.js",
            "deltatech_widget_wizard/static/src/js/step_wizard_view.esm.js",
            "deltatech_widget_wizard/static/src/xml/step_wizard.xml",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_wizard/static/tests/step_wizard.test.js",
        ],
        "web.assets_tests": [
            "deltatech_widget_wizard/static/tests/tours/step_wizard_export_tour.esm.js",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "consultant_sheet": "full",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
