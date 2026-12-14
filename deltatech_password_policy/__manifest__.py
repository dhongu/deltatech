# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
{
    "name": "Password Policy",
    "summary": "Password complexity (upper/lower case, digits, symbols), personal data and "
    "common passwords blocked, password expiry, history and account lockout",
    "version": "20.0.1.0.0",
    "author": "Terrabit, Dorin Hongu",
    "website": "https://www.terrabit.ro",
    "license": "OPL-1",
    "category": "Hidden/Tools",
    "depends": [
        # standard length rule, password_meter widget and the Settings block extended here
        "auth_password_policy",
        # token-based reset page where a user with an expired password sets a new one
        "auth_signup",
    ],
    "data": [
        "views/res_config_settings_views.xml",
        "views/res_users_views.xml",
        "views/auth_signup_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "deltatech_password_policy/static/src/js/*.esm.js",
            "deltatech_password_policy/static/src/scss/*.scss",
        ],
    },
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
    "images": ["static/description/main_screenshot.png"],
    "price": 39.00,
    "currency": "EUR",
    "development_status": "Beta",
    "consultant_sheet": "full",
    "maintainers": ["dhongu"],
}
