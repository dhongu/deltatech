# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Purchase Variant Can Be Purchased",
    "summary": "Retired variants cannot be selected or confirmed on purchase orders",
    "version": "19.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Inventory/Purchase",
    "depends": ["deltatech_product_variant_ok", "purchase"],
    "data": [
        "views/purchase_order_views.xml",
    ],
    "auto_install": True,
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "none",
    "maintainers": ["VoicuStefan2001"],
}
