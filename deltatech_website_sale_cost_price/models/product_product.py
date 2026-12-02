# ©  2024 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _website_show_quick_add(self):
        res = super()._website_show_quick_add()
        if res:
            website = self.env["website"].get_current_website()
            if website.prevent_zero_price_sale:
                if self.product_tmpl_id._is_price_below_cost(self, website):
                    return False
        return res

    def _is_add_to_cart_allowed(self):
        res = super()._is_add_to_cart_allowed()
        if res:
            website = self.env["website"].get_current_website()
            if website.prevent_zero_price_sale:
                if self.product_tmpl_id._is_price_below_cost(self, website):
                    return self.env.user.has_group("base.group_system")
        return res
