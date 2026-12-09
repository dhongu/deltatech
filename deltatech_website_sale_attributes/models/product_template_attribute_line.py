# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplateAttributeLine(models.Model):
    _inherit = "product.template.attribute.line"

    def _get_website_visible_value_ids(self):
        """Values of the lines that the online shop may show (Visibility = Visible)."""
        return self.value_ids.filtered(lambda value: value.visibility == "visible")

    def _filter_website_visible(self):
        """Lines that still have at least one value the online shop may show."""
        return self.filtered(lambda line: line._get_website_visible_value_ids())
