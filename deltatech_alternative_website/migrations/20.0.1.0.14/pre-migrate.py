# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tools import SQL

OLD_ANCHOR = "//div[@id='product_detail_main']//form"
NEW_ANCHOR = "//div[@id='o_wsale_product_details_content']/article"


def migrate(cr, version):
    """Point the templates of the module, and their copies made per website, to the product page of 20.0.

    The product page of 20.0 has no form in `product_detail_main`. The templates are updated one by one: when the
    first one has a copy on a website, the page of that website is checked while the second one still has the anchor
    of 19.0, and the update stops. A copy changed on the website is not updated by Odoo at all.
    """
    if not version:
        return
    cr.execute(
        SQL(
            """
            UPDATE ir_ui_view
               SET arch_db = replace(arch_db::text, %(old)s, %(new)s)::jsonb
             WHERE key IN (
                       'deltatech_alternative_website.product_alternative_code',
                       'deltatech_alternative_website.product_used_for'
                   )
               AND strpos(arch_db::text, %(old)s) > 0
            """,
            old=OLD_ANCHOR,
            new=NEW_ANCHOR,
        )
    )
