from odoo import SUPERUSER_ID, api
from odoo.tools import SQL


def migrate(cr, version):
    """Until this version the computed return amount was stored with the sign of the credit notes
    (negative). With the automatic calculation on, flip the stored negative amounts, so the orders
    the daily action no longer recalculates (older than one year) match the new ones."""
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    if not env["ir.config_parameter"].get_bool("deltatech_sale_return_cause.auto_calculate", True):
        return
    cr.execute(SQL("UPDATE sale_order SET return_amount = -return_amount WHERE return_amount < 0"))
