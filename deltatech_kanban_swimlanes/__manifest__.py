# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Kanban Swimlanes",
    "version": "19.0.1.0.1",
    "author": "Terrabit, Voicu Stefan",
    "license": "OPL-1",
    "price": 25.00,
    "currency": "EUR",
    "consultant_sheet": "full",
    "website": "https://www.terrabit.ro",
    "summary": "Kanban grouped on two axes: horizontal swimlanes (salesperson, team, priority) over the usual columns",
    "category": "Productivity",
    "depends": ["web", "web_tour", "bus"],
    "assets": {
        "web.assets_backend": [
            "deltatech_kanban_swimlanes/static/src/**/*",
        ],
        "web.assets_tests": [
            "deltatech_kanban_swimlanes/static/tests/tours/**/*",
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["VoicuStefan2001"],
}
