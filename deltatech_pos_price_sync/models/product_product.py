from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def write(self, vals):
        # standard_price is a company-dependent field owned by the variant, not a field
        # delegated to the template: a direct variant write (manual, import, or the cost update
        # of stock valuation) never goes through ProductTemplate.write, so notify from here.
        # A template write reaches this method through its inverse and notifies itself (#4106).
        templates_to_notify = self.env["product.template"]
        if "standard_price" in vals and not self.env.context.get("pos_price_sync_skip_variant"):
            templates_to_notify = self.product_tmpl_id.filtered("available_in_pos")
        res = super().write(vals)
        templates_to_notify._notify_pos_price_change()
        return res
