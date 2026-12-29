# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _add_archived_combinations(self, products):
        # The variants themselves are still loaded: the POS needs them for refunds and for existing orders,
        # and it hides a whole product when one of its variants is missing.
        self = self.with_context(variant_ok_fields=("variant_sale_ok", "variant_pos_ok"))
        return super()._add_archived_combinations(products)
