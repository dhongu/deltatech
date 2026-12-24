# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "CRM Pipeline Flow",
    "version": "20.0.1.0.2",
    "author": "Terrabit, Voicu Stefan",
    "license": "OPL-1",
    "price": 40.00,
    "currency": "EUR",
    "consultant_sheet": "full",
    "website": "https://www.terrabit.ro",
    "summary": "Sankey diagram of how opportunities flow between CRM stages, where they are won and where they leak",
    "category": "Sales/CRM",
    "depends": ["crm", "mail_tracking"],
    "data": [
        "views/crm_pipeline_flow_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "deltatech_crm_pipeline_flow/static/src/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["VoicuStefan2001"],
}
