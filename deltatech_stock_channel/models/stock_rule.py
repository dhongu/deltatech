# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class StockRule(models.Model):
    _inherit = "stock.rule"

    def _get_custom_move_fields(self):
        return [*super()._get_custom_move_fields(), "stock_channel_id"]
