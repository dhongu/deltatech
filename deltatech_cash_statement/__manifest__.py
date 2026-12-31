# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

{
    "name": "Cash Statement Extension",
    "summary": "Align cash statement balances with accounting and book cash differences as entries",
    "version": "19.0.3.1.5",
    "author": "Terrabit, Dorin Hongu",
    "license": "OPL-1",
    "consultant_sheet": "full",
    "website": "https://www.terrabit.ro",
    "category": "Accounting",
    "depends": ["account"],
    "data": [
        "wizard/account_cash_update_balances_view.xml",
        "security/ir.model.access.csv",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Mature",
    "maintainers": ["dhongu"],
}
