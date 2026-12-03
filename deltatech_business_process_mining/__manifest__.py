# ©  2026 Terrabit
# See README.rst file on addons root folder for license details


{
    "name": "Business Process Mining",
    "summary": "Discover how documented business processes really run: process map, variants, "
    "bottlenecks, conformance and SLA from Odoo document history",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "consultant_sheet": "full",
    "category": "Generic Modules/Other",
    "depends": ["deltatech_business_process"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/business_transaction_view.xml",
        "views/business_process_step_view.xml",
        "views/business_process_case_view.xml",
        "views/business_process_variant_view.xml",
        "views/business_process_view.xml",
        "views/menu.xml",
        "data/ir_cron_data.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "deltatech_business_process_mining/static/src/explorer/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
