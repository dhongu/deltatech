# ©  2015-2019 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    weight_gross = fields.Float(
        "Gross Weight",
        digits="Stock Weight",
        help="The gross weight in Kg.",
        compute="_compute_weights",
        store=True,
        readonly=False,
        precompute=True,
    )
    weight_net = fields.Float(
        "Net Weight",
        digits="Stock Weight",
        help="The net weight in Kg.",
        compute="_compute_weights",
        store=True,
        readonly=False,
        precompute=True,
    )

    # The product weight is not a dependency on purpose: changing it on the
    # product must not rewrite the weights of existing documents.
    @api.depends("order_line.product_id", "order_line.product_uom_qty", "order_line.product_uom_id")
    def _compute_weights(self):
        for order in self:
            gross_weight = 0.0
            net_weight = 0.0
            for line in order.order_line.filtered("product_id"):
                line_gross, line_net = line.product_id._get_line_weights(line.product_uom_qty, line.product_uom_id)
                gross_weight += line_gross
                net_weight += line_net
            order.weight_gross = gross_weight
            order.weight_net = net_weight
