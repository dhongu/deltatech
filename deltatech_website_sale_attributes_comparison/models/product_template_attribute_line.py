# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplateAttributeLine(models.Model):
    _inherit = "product.template.attribute.line"

    def _prepare_categories_for_display_in_specs_table(self):
        # Lines whose values are all hidden get no row in the Specifications table
        # (and an attribute category left without lines gets no header).
        return super(
            ProductTemplateAttributeLine, self._filter_website_visible()
        )._prepare_categories_for_display_in_specs_table()
