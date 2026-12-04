# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

{
    "name": "Import Journal Entries, Invoices and Opening Balances from Excel",
    "summary": "Import journal entries excel, import invoices excel, opening balance import: "
    "XLSX/CSV with column mapping, dry run, VAT grids and lock dates",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "support": "support@terrabit.ro",
    "category": "Accounting/Accounting",
    "depends": ["deltatech_import_lines", "account"],
    "license": "OPL-1",
    "price": 25.00,
    "currency": "EUR",
    "consultant_sheet": "full",
    "data": [
        "security/ir.model.access.csv",
        "views/import_lines_mapping_view.xml",
        "wizard/import_lines_account_wizard_view.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
