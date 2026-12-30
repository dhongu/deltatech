# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def write(self, vals):
        res = super().write(vals)
        if "rent_ok" in vals:
            # `_get_first_possible_variant_id` is cached and depends on the products that are only rented
            self.env.registry.clear_cache()
        return res

    def _get_combination_ok_fields(self):
        # used by the product configurator, the order grid and the online shop
        return super()._get_combination_ok_fields() or ("variant_sale_ok",)
