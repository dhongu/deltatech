# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details


{
    "name": "Expenses Deduction",
    "summary": "Cash advances settled with an expense report (account 542)",
    "version": "19.0.3.13.0",
    "category": "Accounting & Finance",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "support": "support@terrabit.ro",
    "depends": [
        "l10n_ro",
        "account",
        "product",
        "hr",
        "deltatech_partner_generic",
        # "deltatech_payment_to_statement",
    ],
    "license": "OPL-1",
    "consultant_sheet": "full",
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/deltatech_expenses_deduction_view.xml",
        "views/deltatech_expenses_deduction_report.xml",
        "views/report_expenses.xml",
        "views/account_journal_view.xml",
        "views/hr_employee_view.xml",
        "views/res_config_settings_view.xml",
        "data/data.xml",
        "data/advance_deadline.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Mature",
    "maintainers": ["dhongu"],
}
