# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    product_id = fields.Many2one(domain=[("purchase_ok", "=", True), ("variant_purchase_ok", "=", True)])
