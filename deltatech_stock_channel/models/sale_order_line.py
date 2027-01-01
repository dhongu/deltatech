# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    stock_channel_free_qty = fields.Float(
        string="Free in Channel",
        digits="Product Unit",
        compute="_compute_stock_channel_free_qty",
        help="Free stock in the locations of the channel, in the unit of measure of the line.",
    )
    stock_channel_short = fields.Boolean(compute="_compute_stock_channel_free_qty")

    def _use_stock_channel(self):
        """Whether the line is delivered from the stock of the channel."""
        self.ensure_one()
        product = self.product_id
        # A kit has no stock of its own (field of the mrp module).
        is_kit = "is_kits" in product._fields and product.is_kits
        return bool(
            self.order_id.stock_channel_id
            and not self.display_type
            and product.is_storable
            and not self.is_mto
            and not is_kit
        )

    @api.depends("product_id", "product_uom_id", "product_uom_qty", "order_id.stock_channel_id", "order_id.state")
    def _compute_stock_channel_free_qty(self):
        self.stock_channel_free_qty = 0.0
        self.stock_channel_short = False
        lines = self.filtered(lambda line: line.state in ("draft", "sent") and line._use_stock_channel())
        for channel, channel_lines in lines.grouped(lambda line: line.order_id.stock_channel_id).items():
            free = channel_lines.product_id._channel_free_qty(channel)
            for line in channel_lines:
                product_uom = line.product_id.uom_id
                quantity = product_uom._compute_quantity(free[line.product_id._origin.id], line.product_uom_id)
                line.stock_channel_free_qty = quantity
                line.stock_channel_short = line.product_uom_id.compare(line.product_uom_qty, quantity) > 0

    def _prepare_procurement_values(self):
        values = super()._prepare_procurement_values()
        if self.order_id.stock_channel_id:
            values["stock_channel_id"] = self.order_id.stock_channel_id.id
        return values
