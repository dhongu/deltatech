# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
{
    "images": ["static/description/main_screenshot.png"],
    "name": "Grid Table",
    "summary": "Virtual scrolling through tens of thousands of list rows, totals over the whole search "
    "and frozen left columns remembered per user",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "category": "Hidden/Tools",
    "license": "OPL-1",
    "consultant_sheet": "full",
    "price": 39.00,
    "currency": "EUR",
    "depends": ["web"],
    "data": ["security/ir.model.access.csv", "security/grid_table_preference_security.xml"],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_grid_table/static/src/grid_table/grid_table_model.esm.js",
            "deltatech_widget_grid_table/static/src/grid_table/grid_table_renderer.esm.js",
            "deltatech_widget_grid_table/static/src/grid_table/grid_table_controller.esm.js",
            "deltatech_widget_grid_table/static/src/grid_table/grid_table_view.esm.js",
            "deltatech_widget_grid_table/static/src/grid_table/grid_table.xml",
            "deltatech_widget_grid_table/static/src/grid_table/grid_table.scss",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_grid_table/static/tests/grid_table.test.js",
        ],
    },
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
