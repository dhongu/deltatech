# ©  2015-2023 Deltatech
# See README.rst file on addons root folder for license details
{
    "images": ["static/description/main_screenshot.png"],
    "name": "Stock Close",
    "summary": "Closed stock moves left out of the storage sheet",
    "version": "19.0.1.1.6",
    "author": "Terrabit, Dorin Hongu, Dan Stoica",
    "website": "https://www.terrabit.ro",
    "support": "support@terrabit.ro",
    "category": "Warehouse",
    "depends": ["stock_account", "l10n_ro_stock_report"],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_report_view.xml",
        "views/stock_move_view.xml",
        "wizard/stock_close_moves_view.xml",
    ],
    "price": 0.00,
    "currency": "EUR",
    "license": "AGPL-3",
    "consultant_sheet": "full",
    # "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "installable": False,
    "maintainers": ["dhongu", "danila12"],
}
