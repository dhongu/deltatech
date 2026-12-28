# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    pos_product_card_code = fields.Selection(related="pos_config_id.product_card_code", readonly=False, required=True)
    pos_line_show_reference = fields.Boolean(related="pos_config_id.line_show_reference", readonly=False)
