# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _prepare_categories_for_display(self):
        """Leave the hidden attribute values out of the comparison page.

        Core returns, per product, the variant's own values
        (``product.template.attribute.value``) or, for ``no_variant``
        attributes, all the values of the line (``product.attribute.value``).
        Both are filtered on the value's Visibility; an attribute left with no
        value for any product, and a category left with no attribute, are
        dropped so the page shows no empty rows.
        """
        categories = super()._prepare_categories_for_display()
        for category in list(categories):
            attributes = categories[category]
            for attribute in list(attributes):
                values_by_product = attributes[attribute]
                for product, values in values_by_product.items():
                    values_by_product[product] = values.filtered(self._is_website_visible_value)
                if not any(values_by_product.values()):
                    del attributes[attribute]
            if not attributes:
                del categories[category]
        return categories

    @staticmethod
    def _is_website_visible_value(value):
        if value._name == "product.template.attribute.value":
            return value.website_visible
        return value.visibility == "visible"
