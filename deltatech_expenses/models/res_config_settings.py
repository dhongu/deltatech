# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    expenses_unjustified_advance_policy = fields.Selection(
        related="company_id.expenses_unjustified_advance_policy", readonly=False, required=True
    )
    expenses_deadline_user_id = fields.Many2one(related="company_id.expenses_deadline_user_id", readonly=False)
