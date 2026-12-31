# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _prepare_categories_for_display(self):
        """Product comparison page: the values hidden from the online shop are left out.

        A product left without a value shows the dash of the standard page; an attribute left
        without a value on every product, and a category left without attributes, are dropped,
        so the page shows no empty rows."""
        categories = super()._prepare_categories_for_display()
        for category, attributes in list(categories.items()):
            for attribute, products in list(attributes.items()):
                for product, values in products.items():
                    products[product] = values.filtered(lambda value: value._is_website_visible())
                if not any(products.values()):
                    del attributes[attribute]
            if not attributes:
                del categories[category]
        return categories
