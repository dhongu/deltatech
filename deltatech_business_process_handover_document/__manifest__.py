# ©  2023 Deltatech
# See README.rst file on addons root folder for license details


{
    "name": "Business Process Handover Document",
    "summary": "Print a PDF handover document for a business project and its developments",
    "version": "19.0.0.0.11",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "consultant_sheet": "simple",
    "category": "Generic Modules/Other",
    "depends": ["deltatech_business_process"],
    "data": [
        "report/paperforat_a4_bp.xml",
        "views/business_project_view.xml",
        "views/business_area_view.xml",
        "report/verbal_process_report.xml",
        "report/verbal_process_template.xml",
    ],
    "development_status": "Production/Stable",
    "images": ["static/description/main_screenshot.png"],
    "maintainers": ["dhongu", "VoicuStefan2001"],
    "application": True,
}
