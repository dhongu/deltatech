# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.fields import Domain


class StockQuant(models.Model):
    _inherit = "stock.quant"

    def _get_gather_domain(self, product_id, location_id, lot_id=None, package_id=None, owner_id=None, strict=False):
        domain = super()._get_gather_domain(product_id, location_id, lot_id, package_id, owner_id, strict)
        # the disassembly report takes only the own stock of the company: the stock of other owners
        # (consignment) is left out before the removal strategy picks the quants
        owner_ids = self.env.context.get("disassembly_owner_ids")
        if owner_ids is not None and not owner_id:
            domain = Domain.AND([domain, Domain("owner_id", "in", owner_ids)])
        return domain
