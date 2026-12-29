# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _is_purchasable(self) -> bool:
        return super()._is_purchasable() and not self._filter_retired("variant_sale_ok")
