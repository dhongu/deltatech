# © 2026 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Product Variant Can Be Sold / Purchased",
    "summary": "Retire a single product variant from sales or purchases without archiving it",
    "version": "20.0.1.0.0",
    "author": "Terrabit, Voicu Stefan",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Sales/Sales",
    "depends": ["product"],
    "data": [
        "views/product_product_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "consultant_sheet": "simple",
    "maintainers": ["VoicuStefan2001"],
}
