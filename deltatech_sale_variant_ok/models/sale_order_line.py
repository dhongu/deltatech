# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    # `_domain_product_id` is also the domain of `product_template_id`, which has no such checkbox
    product_id = fields.Many2one(domain=lambda self: [*self._domain_product_id(), ("variant_sale_ok", "=", True)])

    @api.constrains("product_id")
    def _check_variant_sale_ok(self):
        """Runs only for new lines or when the product changes: existing orders are not affected"""
        retired = self.product_id._filter_retired("variant_sale_ok")
        if retired:
            raise ValidationError(
                self.env._(
                    "These product variants are retired from sales and cannot be added to an order:\n%(variants)s",
                    variants="\n".join(f"- {name}" for name in retired.mapped("display_name")),
                )
            )
