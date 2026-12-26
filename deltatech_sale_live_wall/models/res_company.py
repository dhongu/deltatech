# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    live_wall_monthly_target = fields.Monetary(
        string="Monthly Sales Target",
        help="Untaxed value of the orders to confirm in a month. The Live Wall shows the progress to it.",
    )
