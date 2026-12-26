# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    purchase_split_refund = fields.Boolean(related="company_id.purchase_split_refund", readonly=False)
