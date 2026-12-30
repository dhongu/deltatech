# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from collections import defaultdict

from odoo import models
from odoo.fields import Domain


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _channel_free_qty(self, channel):
        """Free stock of the channel, by product id, in the unit of measure of the product.

        The stock of its locations, without what is already reserved, plus the internal transfers reserved
        towards them.
        """
        result = defaultdict(float)
        if not self or not channel:
            return result
        locations = channel.sudo().line_ids.location_id
        foreign = channel._get_foreign_locations(channel)
        inside = Domain("location_id", "child_of", locations.ids)
        if foreign:
            inside &= ~Domain("location_id", "child_of", foreign.ids)
        products = Domain("product_id", "in", self.ids)
        for product, quantity, reserved in (
            self.env["stock.quant"]
            .sudo()
            ._read_group(
                products & inside & Domain("location_id.usage", "=", "internal"),
                ["product_id"],
                ["quantity:sum", "reserved_quantity:sum"],
            )
        ):
            result[product.id] += quantity - reserved
        incoming = (
            products
            & Domain("state", "in", ("assigned", "partially_available"))
            & Domain("location_dest_id", "child_of", locations.ids)
            & Domain("location_id.usage", "=", "internal")
        )
        if foreign:
            incoming &= ~Domain("location_dest_id", "child_of", foreign.ids)
        for product, quantity in (
            self.env["stock.move.line"].sudo()._read_group(incoming, ["product_id"], ["quantity_product_uom:sum"])
        ):
            result[product.id] += quantity
        return result
