# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _get_combination_ok_fields(self):
        # used by the product configurator, the order grid and the online shop
        return super()._get_combination_ok_fields() or ("variant_sale_ok",)
