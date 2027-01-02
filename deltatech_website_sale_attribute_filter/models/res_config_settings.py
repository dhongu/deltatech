# © 2027 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    shop_filter_no_reload = fields.Boolean(related="website_id.shop_filter_no_reload", readonly=False)
