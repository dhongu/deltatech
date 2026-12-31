# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models
from odoo.tools import SQL


class PurchaseReport(models.Model):
    _inherit = "purchase.report"

    manufacturer_id = fields.Many2one("res.partner", string="Manufacturer", readonly=True)

    def _select_list(self, table):
        return super()._select_list(table) + [
            SQL("%s AS manufacturer_id", table.product_id.product_tmpl_id.manufacturer_id),
        ]

    def _groupby_list(self, table):
        return super()._groupby_list(table) + [table.product_id.product_tmpl_id.manufacturer_id]
