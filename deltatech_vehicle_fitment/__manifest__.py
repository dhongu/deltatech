# © 2026 Terrabit
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on the addons root folder for license details

{
    "name": "Vehicle Fitment",
    "version": "19.0.1.2.1",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "summary": "Parts compatibility with vehicles and machinery (brand, series, model)",
    "category": "Sales",
    "depends": ["sale"],
    "license": "OPL-1",
    "consultant_sheet": "full",
    "data": [
        "security/ir.model.access.csv",
        "views/vehicle_type_views.xml",
        "views/vehicle_brand_views.xml",
        "views/vehicle_series_views.xml",
        "views/vehicle_attribute_views.xml",
        "views/vehicle_model_views.xml",
        "views/vehicle_fitment_views.xml",
        "views/product_template_views.xml",
        "views/menus.xml",
        "views/res_config_settings_views.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
