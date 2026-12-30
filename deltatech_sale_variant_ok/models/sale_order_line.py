# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    product_id = fields.Many2one(domain=lambda self: self._domain_product_id_variant_ok())
    # The standard field copies the whole domain of `product_id`, but templates do not have the checkbox of the
    # variant: `sale_ok` is enough, because it is unticked together with the last variant that can be sold.
    product_template_id = fields.Many2one(
        domain=lambda self: self._fields["product_id"]._description_domain(
            self.with_context(skip_variant_sale_ok_domain=True).env
        )
    )

    @api.model
    def _get_variant_sale_ok_domain(self):
        # The standard domain accepts a product that is not sold only for rental: its variants are not retired
        return ["|", ("variant_sale_ok", "=", True), ("sale_ok", "=", False)]

    def _domain_product_id_variant_ok(self):
        domain = self._domain_product_id()
        if self.env.context.get("skip_variant_sale_ok_domain"):
            return domain
        variant_domain = self._get_variant_sale_ok_domain()
        if isinstance(domain, str):
            # expression evaluated by the web client, for example the one of sale_renting
            return f"({domain}) + {variant_domain}"
        return [*domain, *variant_domain]

    def _is_rental_line(self):
        self.ensure_one()
        return "is_rental" in self._fields and (self.is_rental or self.order_id.is_rental_order)

    @api.constrains("product_id")
    def _check_variant_sale_ok(self):
        """Runs only for new lines or when the product changes: existing orders are not affected"""
        retired = self.product_id._filter_retired("variant_sale_ok")
        # the products that are only rented are accepted only on rental orders
        sale_products = self.filtered(lambda line: not line._is_rental_line()).product_id
        retired |= sale_products._filter_rental_only().filtered("product_template_attribute_value_ids")
        if retired:
            raise ValidationError(
                self.env._(
                    "These product variants are retired from sales and cannot be added to an order:\n%(variants)s",
                    variants="\n".join(f"- {name}" for name in retired.mapped("display_name")),
                )
            )
