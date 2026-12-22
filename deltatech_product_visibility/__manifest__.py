# ©  2025 Terrabit
#              Voicu Stefan <stefan(@)terrabit(.)ro
# See README.rst file on addons root folder for license details

{
    "name": "Product Website Visibility Score",
    "summary": "Colored website visibility score for products (traffic light + breakdown by criterion)",
    "version": "19.0.1.0.7",
    "author": "Terrabit, Voicu Stefan",
    "license": "OPL-1",
    "website": "https://www.terrabit.ro",
    "category": "Website/eCommerce",
    "depends": ["website_sale"],
    "data": [
        "security/ir.model.access.csv",
        "data/product_visibility_criterion_data.xml",
        "views/visibility_criterion_view.xml",
        "views/product_template_view.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu", "VoicuStefan2001"],
    "consultant_sheet": "full",
}
