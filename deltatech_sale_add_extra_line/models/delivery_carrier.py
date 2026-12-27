# ©  2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo import models


class DeliveryCarrier(models.Model):
    _inherit = "delivery.carrier"

    def rate_shipment(self, order):
        # "Free if order amount is above"
        return super().rate_shipment(order.with_context(exclude_protected_extra_lines=True))

    def _get_price_available(self, order):
        # The rules based on the order amount; also called directly, when the delivery is sent.
        # Not covered: `stock_delivery` checks "Free if order amount is above" again in
        # `stock.picking.send_to_shipper`, on the order total, deposits included.
        return super()._get_price_available(order.with_context(exclude_protected_extra_lines=True))
