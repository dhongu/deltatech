# ©  2024 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details
{
    "name": "Price Without Tax on Website",
    "summary": "Display Product Price Without Tax",
    "category": "Website",
    "version": "19.0.1.0.9",
    "author": "Terrabit, Dorin Hongu",
    "license": "OPL-1",
    "consultant_sheet": "simple",
    "website": "https://www.terrabit.ro",
    "depends": ["website", "website_sale"],
    "data": ["views/templates.xml"],
    "assets": {
        "web.assets_frontend": ["deltatech_website_price_without_tax/static/src/js/price_without_tax.esm.js"],
        "web.assets_tests": ["deltatech_website_price_without_tax/static/tests/tours/*.js"],
    },
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Mature",
    "maintainers": ["dhongu"],
}
