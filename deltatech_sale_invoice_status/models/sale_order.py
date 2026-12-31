# ©  2008-2026 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import api, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.depends("state", "order_line.invoice_status")
    def _compute_invoice_status(self):
        """Nothing to invoice while only services are ready and other lines wait for delivery.

        The rule is not set on ``sale.order.line._can_be_invoiced_alone``, because the discount
        wizard uses that hook too and would skip the service lines.
        """
        res = super()._compute_invoice_status()
        for order in self.filtered(lambda o: o.invoice_status == "to invoice"):
            lines = order.order_line.filtered(lambda line: not line.is_downpayment and not line.display_type)
            if "no" not in lines.mapped("invoice_status"):
                continue
            ready_lines = lines.filtered(lambda line: line.invoice_status == "to invoice")
            if all(
                not line.product_id or line.product_id.type == "service" or not line._can_be_invoiced_alone()
                for line in ready_lines
            ):
                order.invoice_status = "no"
        return res
