# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    sale_currency_print_rate = fields.Boolean(
        string="Print the Rate of the Sales Order",
        help="On the invoices of sales orders in another currency, print the rate used for the order prices "
        "below the totals.",
    )
    sale_currency_print_totals = fields.Boolean(
        string="Print the Totals in the Sales Order Currency",
        help="On the invoices of sales orders in another currency, print the totals in the order currency "
        "below the legal totals.",
    )
