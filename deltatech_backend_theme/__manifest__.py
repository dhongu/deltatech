# © 2027 Terrabit
# See README.rst file on addons root folder for license details

{
    "name": "Backend Theme",
    "version": "19.0.1.0.1",
    "author": "Terrabit, Dorin Hongu",
    "license": "OPL-1",
    "consultant_sheet": "full",
    "website": "https://www.terrabit.ro",
    "summary": "Backend colors per company: four ready-made palettes or one generated from the company logo",
    "category": "Productivity",
    "depends": ["web", "base_setup"],
    "data": [
        "views/webclient_templates.xml",
        "views/res_config_settings_views.xml",
    ],
    # One stylesheet per palette and mode: the standard bundle with the palette
    # variables in front, so that they win over the "!default" ones of Odoo.
    # The logo palettes include the same base bundles, in ir.asset (see res_company.py).
    "assets": {
        "deltatech_backend_theme.base_light": [
            ("include", "web.assets_web"),
            ("prepend", "deltatech_backend_theme/static/src/scss/theme_light.scss"),
            "deltatech_backend_theme/static/src/scss/navbar.scss",
        ],
        "deltatech_backend_theme.base_dark": [
            ("include", "web.assets_web_dark"),
            ("prepend", "deltatech_backend_theme/static/src/scss/theme_dark.scss"),
            "deltatech_backend_theme/static/src/scss/navbar.scss",
        ],
        "deltatech_backend_theme.midnight_light": [
            ("include", "deltatech_backend_theme.base_light"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/midnight.scss"),
        ],
        "deltatech_backend_theme.midnight_dark": [
            ("include", "deltatech_backend_theme.base_dark"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/midnight.scss"),
        ],
        "deltatech_backend_theme.rosewood_light": [
            ("include", "deltatech_backend_theme.base_light"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/rosewood.scss"),
        ],
        "deltatech_backend_theme.rosewood_dark": [
            ("include", "deltatech_backend_theme.base_dark"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/rosewood.scss"),
        ],
        "deltatech_backend_theme.sage_light": [
            ("include", "deltatech_backend_theme.base_light"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/sage.scss"),
        ],
        "deltatech_backend_theme.sage_dark": [
            ("include", "deltatech_backend_theme.base_dark"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/sage.scss"),
        ],
        "deltatech_backend_theme.mocha_light": [
            ("include", "deltatech_backend_theme.base_light"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/mocha.scss"),
        ],
        "deltatech_backend_theme.mocha_dark": [
            ("include", "deltatech_backend_theme.base_dark"),
            ("prepend", "deltatech_backend_theme/static/src/scss/palettes/mocha.scss"),
        ],
    },
    "images": ["static/description/main_screenshot.png"],
    "uninstall_hook": "uninstall_hook",
    "development_status": "Beta",
    "maintainers": ["dhongu"],
}
