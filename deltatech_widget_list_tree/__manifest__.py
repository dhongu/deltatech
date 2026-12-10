# ©  2026 Deltatech
# See README.rst file on addons root folder for license details
{
    "images": ["static/description/main_screenshot.png"],
    "name": "List Tree",
    "summary": "Show the list of a hierarchical model as a tree, with collapsible branches and subtree totals",
    "version": "20.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "category": "Hidden/Tools",
    "license": "OPL-1",
    "price": 15.00,
    "currency": "EUR",
    "depends": ["web"],
    "data": [],
    "assets": {
        "web.assets_backend": [
            "deltatech_widget_list_tree/static/src/list_tree/list_tree_model.esm.js",
            "deltatech_widget_list_tree/static/src/list_tree/list_tree_renderer.esm.js",
            "deltatech_widget_list_tree/static/src/list_tree/list_tree_controller.esm.js",
            "deltatech_widget_list_tree/static/src/list_tree/list_tree_view.esm.js",
            "deltatech_widget_list_tree/static/src/list_tree/list_tree.xml",
            "deltatech_widget_list_tree/static/src/list_tree/list_tree.scss",
        ],
        "web.assets_unit_tests": [
            "deltatech_widget_list_tree/static/tests/list_tree.test.js",
        ],
    },
    "consultant_sheet": "full",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
