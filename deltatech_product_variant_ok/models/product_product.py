# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.tools import SQL


class ProductProduct(models.Model):
    _inherit = "product.product"

    variant_sale_ok = fields.Boolean(
        string="Variant Can Be Sold",
        default=True,
        tracking=True,
        help="Untick to retire only this variant from sales. The variant stays active: "
        "its stock, prices and existing documents are kept.",
    )
    variant_purchase_ok = fields.Boolean(
        string="Variant Can Be Purchased",
        default=True,
        tracking=True,
        help="Untick to retire only this variant from purchases. The variant stays active: "
        "its stock, prices and existing documents are kept.",
    )

    @api.model
    def _get_variant_ok_fields(self):
        """Checkbox of the variant -> matching checkbox of the product template"""
        return {
            "variant_sale_ok": "sale_ok",
            "variant_purchase_ok": "purchase_ok",
        }

    @api.model
    def _init_variant_ok(self, field_names):
        """At installation, the variants of an unticked template start unticked"""
        mapping = self._get_variant_ok_fields()
        self.env["product.template"].flush_model()
        self.flush_model()
        for field_name in field_names:
            self.env.cr.execute(
                SQL(
                    """
                    UPDATE product_product
                       SET %(variant_ok)s = FALSE
                      FROM product_template
                     WHERE product_template.id = product_product.product_tmpl_id
                       AND product_template.%(template_ok)s IS NOT TRUE
                    """,
                    variant_ok=SQL.identifier(field_name),
                    template_ok=SQL.identifier(mapping[field_name]),
                )
            )
        self.invalidate_model(field_names)

    def _filter_retired(self, *field_names):
        """Variants with at least one of the checkboxes unticked.

        Products without attributes are left out: for them the checkbox of the template
        decides, exactly as in standard Odoo (delivery, tip or expense products are used
        on documents although they are not marked as sellable).
        """
        return self.filtered(
            lambda product: product.product_template_attribute_value_ids
            and not all(product[field_name] for field_name in field_names)
        )

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        if self.env.context.get("skip_variant_ok_sync"):
            return products
        for field_name, template_field in self._get_variant_ok_fields().items():
            inherited = self.browse(
                product.id
                for product, vals in zip(products, vals_list, strict=True)
                if field_name not in vals and not product.product_tmpl_id[template_field]
            )
            inherited.with_context(skip_variant_ok_sync=True).write({field_name: False})
            (products - inherited)._sync_variant_ok_to_template(field_name)
        return products

    def write(self, vals):
        res = super().write(vals)
        changed = [field_name for field_name in self._get_variant_ok_fields() if field_name in vals]
        if changed:
            # `_get_first_possible_variant_id` is cached and depends on the retired variants
            self.env.transaction.invalidate_ormcache()
            if not self.env.context.get("skip_variant_ok_sync"):
                for field_name in changed:
                    self._sync_variant_ok_to_template(field_name)
        return res

    def _sync_variant_ok_to_template(self, field_name):
        """The template is ticked as long as one of its variants is ticked"""
        template_field = self._get_variant_ok_fields()[field_name]
        for template in self.product_tmpl_id:
            variants = template.with_context(active_test=True).product_variant_ids
            template_ok = any(variants.mapped(field_name))
            if template_ok == template[template_field]:
                continue
            if not template_ok and (not variants or template.has_dynamic_attributes()):
                # other combinations can still be created on the fly
                continue
            template.with_context(skip_variant_ok_sync=True).write({template_field: template_ok})
