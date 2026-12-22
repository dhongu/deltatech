# ©  2026 Terrabit
# See README.rst file on addons root folder for license details


{
    "name": "Business Process GitHub Sync",
    "summary": "Share an implementation project with the customer through a private GitHub repository",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "consultant_sheet": "full",
    "category": "Generic Modules/Other",
    "depends": ["deltatech_business_process"],
    "data": [
        "security/ir.model.access.csv",
        "security/business_github_outbox_security.xml",
        "data/ir_cron.xml",
        "views/business_project_view.xml",
        "views/business_process_view.xml",
        "views/business_issue_view.xml",
        "views/business_process_test_view.xml",
        "views/business_github_outbox_view.xml",
    ],
    "development_status": "Beta",
    "images": ["static/description/main_screenshot.png"],
    "maintainers": ["dhongu"],
}
