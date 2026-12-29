# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "BoM Cost at Vendor Prices",
    "summary": "Cost of a production batch at the vendor prices for its quantity, compared for several quantities",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Manufacturing/Manufacturing",
    "depends": ["purchase_mrp", "mrp_account"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/mrp_bom_vendor_cost_views.xml",
        "views/mrp_bom_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
