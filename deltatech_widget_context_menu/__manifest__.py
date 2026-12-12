# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
{
    "images": ["static/description/main_screenshot.png"],
    "name": "List Context Menu",
    "summary": "Right-click a list cell to filter on its value, exclude it, group by its column, copy it "
    "or open the related record",
    "version": "20.0.1.1.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "category": "Hidden/Tools",
    "license": "OPL-1",
    "price": 30.00,
    "currency": "EUR",
    "depends": ["web"],
    "data": [],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_context_menu/static/src/context_menu/context_menu.esm.js",
            "deltatech_widget_context_menu/static/src/context_menu/context_menu.xml",
            "deltatech_widget_context_menu/static/src/context_menu/context_menu.scss",
            "deltatech_widget_context_menu/static/src/context_menu/list_renderer.esm.js",
            "deltatech_widget_context_menu/static/src/context_menu/list_controller.esm.js",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_context_menu/static/tests/context_menu.test.js",
        ],
    },
    "consultant_sheet": "full",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
