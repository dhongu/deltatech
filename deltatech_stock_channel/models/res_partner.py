# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    stock_channel_id = fields.Many2one(
        "stock.channel",
        string="Stock Channel",
        company_dependent=True,
        domain="[('company_id', '=', current_company_id)]",
        help="Channel proposed on the orders of the customer, before the channel of the sales team.",
    )
