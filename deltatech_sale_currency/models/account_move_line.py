# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    sale_currency_adjustment = fields.Boolean(
        string="Down Payment Rate Adjustment",
        copy=False,
        help="Line added to bring the part of the delivery covered by a down payment to the rate of the "
        "down payment invoice. It is recomputed when the rate changes.",
    )
