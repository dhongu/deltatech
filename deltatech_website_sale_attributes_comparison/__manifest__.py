# © 2026 Terrabit
# See README.rst file on addons root folder for license details
{
    "images": ["static/description/main_screenshot.png"],
    "name": "eCommerce Attribute Values - Comparison",
    "category": "Website",
    "summary": "Hidden attribute values left out of the Specifications table and the product comparison",
    "version": "19.0.1.0.0",
    "license": "LGPL-3",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "depends": ["deltatech_website_sale_attributes", "website_sale_comparison"],
    "data": [
        "views/website_sale_comparison_templates.xml",
    ],
    "auto_install": True,
    "installable": True,
    "development_status": "Beta",
    "maintainers": ["dhongu"],
    "consultant_sheet": "full",
}
