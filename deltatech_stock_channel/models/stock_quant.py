# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.fields import Domain


class StockQuant(models.Model):
    _inherit = "stock.quant"

    def _get_gather_domain(self, product_id, location_id, lot_id=None, package_id=None, owner_id=None, strict=False):
        domain = super()._get_gather_domain(product_id, location_id, lot_id, package_id, owner_id, strict)
        # Set by ``stock.move._update_reserved_quantity``. The strict searches work on a shelf already chosen.
        excluded = not strict and self.env.context.get("stock_channel_excluded_ids")
        if excluded:
            domain = Domain(domain) & ~Domain("location_id", "child_of", list(excluded))
        return domain
