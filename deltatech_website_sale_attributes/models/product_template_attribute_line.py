# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplateAttributeLine(models.Model):
    _inherit = "product.template.attribute.line"

    def _get_website_visible_value_ids(self):
        """Values of the lines that the online shop may show."""
        return self.value_ids.filtered(lambda value: value._is_website_visible())

    def _filter_website_visible(self):
        """Lines that still have at least one value the online shop may show."""
        return self.filtered(lambda line: line._get_website_visible_value_ids())

    def _prepare_categories_for_display(self):
        """Specifications of the product page: a line with only hidden values is left out, so
        an attribute category (or the whole section) left without lines is not shown."""
        return super(ProductTemplateAttributeLine, self._filter_website_visible())._prepare_categories_for_display()

    def _prepare_single_value_for_display(self):
        """Same rule for the single-value rows of the Specifications table."""
        return super(ProductTemplateAttributeLine, self._filter_website_visible())._prepare_single_value_for_display()
