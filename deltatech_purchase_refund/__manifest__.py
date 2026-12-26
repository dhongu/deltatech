# ©  2015-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

{
    "name": "Refund Purchase",
    "summary": "Vendor credit notes for negative quantities",
    "version": "19.0.1.1.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "live_test_url": "https://www.terrabit.ro/demo/deltatech_purchase_refund?v=19.0",
    "category": "Purchases",
    "depends": ["base", "account", "purchase_stock", "stock"],
    "price": 5.00,
    "currency": "EUR",
    "license": "LGPL-3",
    "data": ["views/account_invoice_view.xml", "views/res_config_settings_view.xml"],
    "images": ["static/description/main_screenshot.png"],
    "installable": True,
    "development_status": "Mature",
    "maintainers": ["dhongu", "VoicuStefan2001"],
}
