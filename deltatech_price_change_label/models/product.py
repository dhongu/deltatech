# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model
    def _get_label_queue_fields(self):
        """Fields that change the label or the presence of the product in the store.
        The bridge modules that print something else on the label add their fields here."""
        return {
            "name",
            "list_price",
            "taxes_id",
            "uom_id",
            "categ_id",
            "company_id",
            "active",
            "sale_ok",
            "type",
            "label_net_content",
            "label_net_content_uom_id",
            "label_unit_price_uom_id",
        }

    def write(self, vals):
        res = super().write(vals)
        if self and self._get_label_queue_fields() & vals.keys():
            self.env["product.label.change"]._record_changes([{"template_ids": self.ids}])
        return res


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model
    def _get_label_queue_fields(self):
        return {"barcode", "default_code", "active", "product_template_attribute_value_ids"}

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        if products:
            self.env["product.label.change"]._record_changes([{"product_ids": products.ids}])
        return products

    def write(self, vals):
        res = super().write(vals)
        if self and self._get_label_queue_fields() & vals.keys():
            self.env["product.label.change"]._record_changes([{"product_ids": self.ids}])
        return res
