# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    stock_reservation_lock = fields.Selection(
        related="company_id.stock_reservation_lock", readonly=False, required=True
    )
