# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    sale_currency_adjustment = fields.Boolean(
        string="Down Payment Rate Adjustment",
        copy=False,
        help="Line added to bring the part of the delivery covered by a down payment to the rate of the "
        "down payment invoice. It is recomputed when the rate changes.",
    )
    sale_source_price_unit = fields.Float(
        string="Price in Order Currency",
        digits="Product Price",
        compute="_compute_sale_source_price_unit",
        help="Unit price divided by the Customer Rate. Empty on the lines which do not come from a sales order, on "
        "the reversed down payments and on their rate adjustment.",
    )

    @api.depends(
        "price_unit",
        "quantity",
        "is_downpayment",
        "sale_currency_adjustment",
        "sale_line_ids",
        "move_id.sale_customer_rate",
        "move_id.sale_source_currency_id",
    )
    def _compute_sale_source_price_unit(self):
        for line in self:
            rate = line.move_id.sale_customer_rate
            if (
                line.move_id.sale_source_currency_id
                and rate > 0
                and line.sale_line_ids
                and not line.sale_currency_adjustment
                and not (line.is_downpayment and line.quantity < 0)
            ):
                line.sale_source_price_unit = line.price_unit / rate
            else:
                line.sale_source_price_unit = 0.0
