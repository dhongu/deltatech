# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    eudr_statement_ids = fields.Many2many(
        "eudr.statement",
        string="EUDR statements",
        compute="_compute_eudr_statement_ids",
        help="Due diligence references of the lots delivered for this invoice.",
    )

    def _compute_eudr_statement_ids(self):
        for move in self:
            statements = self.env["eudr.statement"]
            if move.is_sale_document():
                stock_moves = move.invoice_line_ids.sale_line_ids.move_ids.filtered(lambda m: m.state == "done")
                lines = stock_moves.move_line_ids.filtered(
                    lambda line: line.product_id.product_tmpl_id._eudr_is_tracked()
                )
                statements = lines.lot_id.eudr_all_statement_ids
            move.eudr_statement_ids = statements
