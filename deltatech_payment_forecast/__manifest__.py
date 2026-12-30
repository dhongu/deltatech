# Copyright (c) 2024-now Terrabit Solutions All Rights Reserved

{
    "images": ["static/description/main_screenshot.png"],
    "name": "Payment Forecast",
    "summary": "Generates a report to estimate payments at a certain date",
    "author": "Terrabit, Dorin Hongu",
    "license": "OPL-1",
    "website": "https://www.terrabit.ro",
    "category": "Accounting",
    "version": "19.0.0.0.7",
    "depends": ["account", "deltatech_average_payment_period"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/ir_rule.xml",
        "data/ir_cron.xml",
        "views/payment_forecast.xml",
        "wizard/payment_forecast_wizard.xml",
    ],
    "development_status": "Beta",
    "maintainers": ["dhongu", "danila12"],
}
