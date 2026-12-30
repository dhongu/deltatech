# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.fields import Domain


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _get_product_catalog_domain(self):
        return super()._get_product_catalog_domain() & Domain(self.order_line._get_variant_sale_ok_domain())
