# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import fields, models


class CrmTeam(models.Model):
    _inherit = "crm.team"

    stock_channel_id = fields.Many2one(
        "stock.channel",
        string="Stock Channel",
        company_dependent=True,
        domain="[('company_id', '=', current_company_id)]",
        help="Channel proposed on the orders of the team, when the customer does not have one.",
    )
