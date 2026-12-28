# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Scheduled Reports",
    "summary": "Send any Odoo list by e-mail on a schedule, as a table, XLSX or PDF, with the access rights of "
    "each recipient",
    "version": "19.0.1.0.1",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "price": 50.00,
    "currency": "EUR",
    "category": "Productivity",
    "depends": ["mail", "web"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/ir_cron.xml",
        "report/scheduled_report_templates.xml",
        "views/scheduled_report_log_views.xml",
        "views/scheduled_report_views.xml",
        "wizard/scheduled_report_preview_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
