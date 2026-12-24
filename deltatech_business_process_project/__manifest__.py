# © 2026 Deltatech
# See README.rst file on addons root folder for license details

{
    "name": "Business Process to Project Tasks",
    "summary": "Generate an Odoo project with tasks and sub-tasks from the documented business processes",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "consultant_sheet": "full",
    "category": "Generic Modules/Other",
    "depends": ["deltatech_business_process", "project"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/business_project_generate_tasks_view.xml",
        "views/business_project_view.xml",
        "views/business_process_view.xml",
        "views/project_task_view.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
