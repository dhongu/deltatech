# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _is_add_to_cart_allowed(self):
        return super()._is_add_to_cart_allowed() and not self._filter_retired("variant_sale_ok")
