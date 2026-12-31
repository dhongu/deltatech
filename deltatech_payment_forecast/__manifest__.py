# Copyright (c) 2024-now Terrabit Solutions All Rights Reserved

{
    "images": ["static/description/main_screenshot.png"],
    "name": "Payment Forecast",
    "summary": "Generates a report to estimate payments at a certain date",
    "author": "Terrabit, Dan Stoica",
    "license": "OPL-1",
    "website": "https://www.terrabit.ro",
    "category": "Accounting",
    "version": "20.0.0.0.8",
    "depends": ["account", "deltatech_average_payment_period"],
    "data": [
        "security/groups.xml",
        "security/ir.access.csv",
        "views/payment_forecast.xml",
        "wizard/payment_forecast_wizard.xml",
    ],
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
