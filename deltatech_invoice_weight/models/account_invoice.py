# ©  2015-2019 Deltatech
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class AccountInvoice(models.Model):
    _inherit = "account.move"

    weight = fields.Float(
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
    weight_package = fields.Float("Package Weight", digits="Stock Weight")

    # The product weight is not a dependency on purpose: changing it on the
    # product must not rewrite the weights of existing invoices.
    @api.depends("invoice_line_ids.product_id", "invoice_line_ids.quantity", "invoice_line_ids.product_uom_id")
    def _compute_weights(self):
        for invoice in self:
            gross_weight = 0.0
            net_weight = 0.0
            for line in invoice.invoice_line_ids.filtered("product_id"):
                line_gross, line_net = line.product_id._get_line_weights(line.quantity, line.product_uom_id)
                gross_weight += line_gross
                net_weight += line_net
            invoice.weight = gross_weight
            invoice.weight_net = net_weight
