# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo.tools import SQL

COLUMNS = ("list_price_bronze", "list_price_copper", "list_price_silver", "list_price_gold", "price_issue")


def migrate(cr, version):
    """The category prices are no longer stored (they depend on the company): drop the old single-value columns."""
    for column in COLUMNS:
        cr.execute(SQL("ALTER TABLE product_template DROP COLUMN IF EXISTS %s", SQL.identifier(column)))
