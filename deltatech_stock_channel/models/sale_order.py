# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.sql import column_exists, create_column


class SaleOrder(models.Model):
    _inherit = "sale.order"

    stock_channel_id = fields.Many2one(
        "stock.channel",
        string="Stock Channel",
        compute="_compute_stock_channel_id",
        store=True,
        readonly=False,
        precompute=True,
        check_company=True,
        index="btree_not_null",
        help="The deliveries of the order reserve only from the locations of the channel.",
    )
    stock_channel_shortage = fields.Text(compute="_compute_stock_channel_shortage")

    def _auto_init(self):
        # The existing orders have no channel: skip the computation for all of them.
        if not column_exists(self.env.cr, "sale_order", "stock_channel_id"):
            create_column(self.env.cr, "sale_order", "stock_channel_id", "int4")
        return super()._auto_init()

    @api.depends("partner_id", "team_id", "company_id")
    def _compute_stock_channel_id(self):
        for order in self:
            if order._origin and order.state not in ("draft", "sent"):
                order.stock_channel_id = order.stock_channel_id
                continue
            partner = order.partner_id.with_company(order.company_id)
            channels = (
                partner.stock_channel_id
                | partner.commercial_partner_id.stock_channel_id
                | order.team_id.with_company(order.company_id).stock_channel_id
            )
            order.stock_channel_id = channels.filtered(lambda c, o=order: c.active and c.company_id == o.company_id)[:1]

    def _get_stock_channel_shortages(self):
        """List of (product, needed quantity, free quantity) that the channel does not cover."""
        self.ensure_one()
        needed = {}
        for line in self.order_line:
            if line._use_stock_channel():
                quantity = line.product_uom_id._compute_quantity(line.product_uom_qty, line.product_id.uom_id)
                needed[line.product_id] = needed.get(line.product_id, 0.0) + quantity
        products = self.env["product.product"].union(*needed)
        free = products._channel_free_qty(self.stock_channel_id)
        return [
            (product, quantity, free[product.id])
            for product, quantity in needed.items()
            if product.uom_id.compare(quantity, free[product.id]) > 0
        ]

    @api.depends(
        "state", "stock_channel_id", "order_line.product_id", "order_line.product_uom_qty", "order_line.product_uom_id"
    )
    def _compute_stock_channel_shortage(self):
        for order in self:
            shortages = []
            if order.stock_channel_id and order.state in ("draft", "sent"):
                shortages = order._get_stock_channel_shortages()
            order.stock_channel_shortage = "\n".join(order._format_stock_channel_shortages(shortages)) or False

    def _format_stock_channel_shortages(self, shortages):
        return [
            self.env._(
                "%(product)s: %(needed)s %(uom)s ordered, %(free)s free in the channel",
                product=product.display_name,
                needed=f"{needed:g}",
                free=f"{free:g}",
                uom=product.uom_id.name,
            )
            for product, needed, free in shortages
        ]

    def write(self, vals):
        if "stock_channel_id" in vals:
            changed = self.filtered(
                lambda o: o.state == "sale" and (o.stock_channel_id.id or False) != (vals["stock_channel_id"] or False)
            )
            if changed:
                raise UserError(
                    self.env._(
                        "The stock channel of a confirmed order cannot be changed: %s",
                        ", ".join(changed.mapped("name")),
                    )
                )
        return super().write(vals)

    def action_confirm(self):
        for order in self.filtered("stock_channel_id.block_sale"):
            shortages = order._get_stock_channel_shortages()
            if shortages:
                raise UserError(
                    self.env._(
                        "The channel %(channel)s does not have enough free stock for the order %(order)s:\n%(products)s",
                        channel=order.stock_channel_id.name,
                        order=order.name,
                        products="\n".join(order._format_stock_channel_shortages(shortages)),
                    )
                )
        return super().action_confirm()
