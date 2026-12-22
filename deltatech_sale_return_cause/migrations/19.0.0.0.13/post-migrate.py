from odoo.tools import SQL
from odoo.tools.safe_eval import safe_eval


def migrate(cr, version):
    """Until this version the computed return amount was stored with the sign of the credit notes
    (negative). With the automatic calculation on, flip the stored negative amounts, so the orders
    the daily action no longer recalculates (older than one year) match the new ones."""
    cr.execute(
        SQL(
            "SELECT value FROM ir_config_parameter WHERE key = %s",
            "deltatech_sale_return_cause.auto_calculate",
        )
    )
    row = cr.fetchone()
    if not safe_eval(row[0] if row else "True"):
        return
    cr.execute(SQL("UPDATE sale_order SET return_amount = -return_amount WHERE return_amount < 0"))
