# ©  2008-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


{
    "name": "Products Code",
    "summary": "Product codification internal",
    "version": "19.0.1.3.0",
    "author": "Terrabit, Dorin Hongu",
    "license": "OPL-1",
    "website": "https://www.terrabit.ro",
    "category": "Sales",
    "depends": ["product", "barcodes"],
    "data": [
        "security/ir.model.access.csv",
        "views/product_view.xml",
        "views/variant_reference_view.xml",
        "wizard/variant_reference_wizard_view.xml",
    ],
    "images": ["static/description/main_screenshot.png"],
    "development_status": "Mature",
    "sequence": 100,
    "maintainers": ["dhongu", "VoicuStefan2001"],
}
