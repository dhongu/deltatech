# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Recent Records",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "license": "OPL-1",
    "price": 15.00,
    "currency": "EUR",
    "consultant_sheet": "full",
    "website": "https://www.terrabit.ro",
    "summary": "Go back to the records you just had open: history in the top bar, pins and Ctrl+K search, on any model",
    "category": "Productivity",
    "depends": ["web", "web_tour", "bus"],
    "data": [
        "security/ir.model.access.csv",
        "security/recent_record_security.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "deltatech_recent_records/static/src/**/*",
        ],
        "web.assets_tests": [
            "deltatech_recent_records/static/tests/tours/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["VoicuStefan2001"],
}
