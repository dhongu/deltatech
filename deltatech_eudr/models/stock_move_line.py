# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    eudr_hs_code_id = fields.Many2one(related="product_id.eudr_hs_code_id", string="HS heading")
    eudr_statement_ids = fields.Many2many(
        "eudr.statement", string="EUDR statements", compute="_compute_eudr_statement_ids"
    )
    eudr_partner_street = fields.Char(related="picking_partner_id.contact_address", string="Partner address")
    eudr_partner_email = fields.Char(related="picking_partner_id.email", string="Partner e-mail")
    eudr_partner_website = fields.Char(related="picking_partner_id.website", string="Partner website")

    def _compute_eudr_statement_ids(self):
        for line in self:
            line.eudr_statement_ids = line.lot_id.eudr_all_statement_ids
