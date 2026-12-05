# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

import logging

from odoo import SUPERUSER_ID, api
from odoo.tools import SQL
from odoo.tools.sql import table_exists

_logger = logging.getLogger(__name__)

OLD_XMLID = ("deltatech_product_category", "product_category_comp_rule")
COMP_RULE = "product.product_category_comp_rule"


def migrate(cr, version):
    """Carry the "share categories" setting over to the standard access of Odoo 20.

    Up to 19.0 the setting toggled this module's own rule
    (deltatech_product_category.product_category_comp_rule). Odoo 20 has its own
    multi-company access on product.category (product.product_category_comp_rule,
    active by default) and the module now toggles that one. The old record is no
    longer declared and is removed at the end of the update.
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    access = env.ref(COMP_RULE, raise_if_not_found=False)
    if not access:
        return
    cr.execute(
        SQL(
            "SELECT model, res_id FROM ir_model_data WHERE module = %s AND name = %s",
            *OLD_XMLID,
        )
    )
    row = cr.fetchone()
    shared = True  # default of the setting in 19.0: the old rule was shipped inactive
    if row:
        model, res_id = row
        table = model.replace(".", "_")
        if table_exists(cr, table):
            cr.execute(SQL("SELECT active FROM %s WHERE id = %s", SQL.identifier(table), res_id))
            old = cr.fetchone()
            if old:
                shared = not old[0]
    access.active = not shared
    _logger.info(
        "deltatech_product_category: product categories %s between companies",
        "shared" if shared else "separated",
    )
