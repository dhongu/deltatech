# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    stock_reservation_lock = fields.Selection(
        [("none", "No"), ("channel", "Transfers with a stock channel"), ("all", "All transfers")],
        string="Lock Reservations",
        default="none",
        required=True,
    )
