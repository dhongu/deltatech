{
    "images": ["static/description/main_screenshot.png"],
    "name": "POS Stock Display",
    "version": "19.0.1.3.0",
    "category": "Point of Sale",
    "summary": "Show stock quantity and price as a badge on POS product cards",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "depends": ["point_of_sale", "stock"],
    "data": [
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "deltatech_pos_stock/static/src/xml/product_card.xml",
            "deltatech_pos_stock/static/src/js/product_card.esm.js",
            "deltatech_pos_stock/static/src/js/pos_stock_synchronisation.esm.js",
            "deltatech_pos_stock/static/src/js/pos_stock_warning.esm.js",
            "deltatech_pos_stock/static/src/xml/stock_shortage_dialog.xml",
            "deltatech_pos_stock/static/src/js/stock_shortage_dialog.esm.js",
            "deltatech_pos_stock/static/src/js/pos_stock_block.esm.js",
            "deltatech_pos_stock/static/src/css/pos_stock.css",
        ],
        "web.assets_tests": [
            "deltatech_pos_stock/static/tests/tours/**/*",
        ],
    },
    "installable": True,
    "license": "LGPL-3",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
