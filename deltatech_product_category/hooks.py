# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


def post_init_hook(env):
    """Keep the categories that existed before installation shared.

    Creating the ``company_id`` column fills the existing rows with the field
    default (the company of the installing user); before installation the
    categories had no company, so they go back to no company.
    """
    env.cr.execute("UPDATE product_category SET company_id = NULL WHERE company_id IS NOT NULL")
    env["product.category"].invalidate_model(["company_id"])
