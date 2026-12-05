# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _prepare_categories_for_display(self):
        """Product comparison page: the values hidden from the online shop are left out
        (a product left without a value shows the dash of the standard page)."""
        categories = super()._prepare_categories_for_display()
        for attributes in categories.values():
            for products in attributes.values():
                for product, values in products.items():
                    products[product] = values.filtered(lambda value: value._is_website_visible())
        return categories
