# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _verify_updated_quantity(self, order_line, product_id, new_qty, uom_id, **kwargs):
        product = self.env["product.product"].browse(product_id)
        if product._filter_retired("variant_sale_ok"):
            # a retired variant already in the cart can be reduced or removed, not increased
            allowed_qty = order_line.product_uom_qty if order_line else 0
            if new_qty > allowed_qty:
                return allowed_qty, self.env._("%(product)s is no longer for sale.", product=product.display_name)
        return super()._verify_updated_quantity(order_line, product_id, new_qty, uom_id, **kwargs)
