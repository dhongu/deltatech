# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    live_wall_currency_id = fields.Many2one(related="company_id.currency_id", string="Live Wall Currency")
    live_wall_monthly_target = fields.Monetary(
        related="company_id.live_wall_monthly_target",
        readonly=False,
        currency_field="live_wall_currency_id",
    )
