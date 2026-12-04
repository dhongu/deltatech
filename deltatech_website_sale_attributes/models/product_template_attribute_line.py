# ©  2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models


class ProductTemplateAttributeLine(models.Model):
    _inherit = "product.template.attribute.line"

    def _prepare_single_value_for_display(self):
        """Specifications table of the product page: a single-value line whose value is
        hidden from the online shop is left out (its value would be shown otherwise)."""
        res = super()._prepare_single_value_for_display()
        for attribute in list(res):
            lines = res[attribute].filtered(lambda line: line.value_ids.filtered(lambda v: v.visibility != "hidden"))
            if lines:
                res[attribute] = lines
            else:
                del res[attribute]
        return res
