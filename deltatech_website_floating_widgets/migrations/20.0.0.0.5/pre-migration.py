# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

# Odoo 20 dropped Font Awesome: map the stored Font Awesome icons to
# Material Symbols / Odoo UI brand icons.

ICON_MAP = {
    "fa-phone": "phone",
    "fa-envelope": "mail",
    "fa-whatsapp": "oi_whatsapp",
    "fa-facebook": "oi_facebook",
    "fa-instagram": "oi_instagram",
    "fa-twitter": "oi_x",
    "fa-linkedin": "oi_linkedin",
    "fa-tiktok": "oi_tiktok",
    "fa-info": "info",
    "fa-question": "question_mark",
    "fa-exclamation": "priority_high",
    "fa-map-marker": "location_on",
    "fa-globe": "public",
    "fa-comment": "chat_bubble",
    "fa-comments": "forum",
    "fa-user": "person",
    "fa-search": "search",
    "fa-external-link": "open_in_new",
    "fa-at": "alternate_email",
    "fa-link": "link",
    "fa-share-alt": "share",
}


def migrate(cr, version):
    if not version:
        return
    for old, new in ICON_MAP.items():
        cr.execute("UPDATE website_floating_widget SET icon = %s WHERE icon = %s", (new, old))
