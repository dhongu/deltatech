# ©  2008-2019 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details


from . import models

COMP_RULE = "product.product_category_comp_rule"


def uninstall_hook(env):
    """Enable again the standard multi-company access on product categories."""
    if access := env.ref(COMP_RULE, raise_if_not_found=False):
        access.active = True
