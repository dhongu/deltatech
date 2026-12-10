# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
{
    "name": "EUDR - Deforestation Regulation (Wood)",
    "summary": "EU Deforestation Regulation 2023/1115: DDS references, origin and "
    "geolocation by lot, printed downstream, 5-year register, TRACES verification",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Inventory/Inventory",
    "depends": [
        # lots, moves and the consume/produce links used for manufacturing
        "stock",
        # DDS references entered on receipts of purchase orders
        "purchase_stock",
        # references printed on deliveries of sale orders, invoice -> delivered lots
        "sale_stock",
        # references printed on the customer invoice
        "account",
    ],
    "data": [
        "security/eudr_security.xml",
        "security/ir.model.access.csv",
        "security/eudr_rules.xml",
        "data/eudr_hs_code_data.xml",
        "views/eudr_hs_code_views.xml",
        "views/eudr_production_place_views.xml",
        "views/eudr_statement_views.xml",
        "views/product_template_views.xml",
        "views/stock_lot_views.xml",
        "views/stock_picking_views.xml",
        "views/stock_move_line_views.xml",
        "views/res_config_settings_views.xml",
        "views/eudr_menus.xml",
        "report/report_deliveryslip.xml",
        "report/report_invoice.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "price": 300.00,
    "currency": "EUR",
    "development_status": "Beta",
    "consultant_sheet": "full",
    "maintainers": ["dhongu"],
}
