# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models
from odoo.fields import Domain


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.model
    def _get_variant_ok_context(self):
        return {"variant_ok_fields": ("variant_purchase_ok",)}

    def onchange(self, values, field_names, fields_spec):
        # the purchase grid is built in an onchange and must look at the purchase checkbox, not at the sales one
        self = self.with_context(**self._get_variant_ok_context())
        return super().onchange(values, field_names, fields_spec)

    def _get_product_catalog_domain(self):
        return super()._get_product_catalog_domain() & Domain("variant_purchase_ok", "=", True)

    def _confirmation_error_message(self):
        error_message = super()._confirmation_error_message()
        if error_message:
            return error_message
        retired = self.order_line.product_id._filter_retired("variant_purchase_ok")
        if retired:
            return self.env._(
                "These product variants are retired from purchases. Remove them before confirming %(order)s:\n%(variants)s",
                order=self.display_name,
                variants="\n".join(f"- {name}" for name in retired.mapped("display_name")),
            )
        return error_message
