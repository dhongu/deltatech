# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import models


class SaleOrderDiscount(models.TransientModel):
    _inherit = "sale.order.discount"

    def _get_discountable_order_lines(self):
        return super()._get_discountable_order_lines().filtered(lambda li: not li._is_protected_extra_line())
