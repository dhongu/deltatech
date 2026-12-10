# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
from odoo import fields, models


class StockLot(models.Model):
    _inherit = "stock.lot"

    eudr_statement_ids = fields.Many2many(
        "eudr.statement", "eudr_lot_statement_rel", "lot_id", "statement_id", string="EUDR statements (own)"
    )
    eudr_production_place_ids = fields.Many2many(
        "eudr.production.place",
        "eudr_lot_production_place_rel",
        "lot_id",
        "place_id",
        string="Production places (own)",
    )
    eudr_all_statement_ids = fields.Many2many(
        "eudr.statement",
        string="EUDR statements",
        compute="_compute_eudr_all",
        help="Statements of this lot and of the lots consumed to produce it.",
    )
    eudr_all_production_place_ids = fields.Many2many(
        "eudr.production.place",
        string="Production places",
        compute="_compute_eudr_all",
    )
    eudr_relevant = fields.Boolean(related="product_id.eudr_relevant")

    def _eudr_source_lots(self):
        """This lot and, recursively, every lot consumed to produce it."""
        lots = self.env["stock.lot"]
        todo = self
        while todo:
            lots |= todo
            produce_lines = self.env["stock.move.line"].search(
                [("lot_id", "in", todo.ids), ("state", "=", "done"), ("consume_line_ids", "!=", False)]
            )
            todo = produce_lines.consume_line_ids.lot_id - lots
        return lots

    def _compute_eudr_all(self):
        for lot in self:
            sources = lot._eudr_source_lots() if lot.id else lot
            lot.eudr_all_statement_ids = sources.eudr_statement_ids
            lot.eudr_all_production_place_ids = sources.eudr_production_place_ids
