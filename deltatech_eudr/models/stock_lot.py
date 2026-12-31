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

    def _eudr_sources_by_lot(self):
        """For every lot, the lot itself and, recursively, every lot consumed to produce it.
        One search per production level for the whole recordset, not one per lot."""
        consumed_by_lot = {}
        seen = set(self.ids)
        todo = self.filtered("id")
        while todo:
            produce_lines = self.env["stock.move.line"].search(
                [("lot_id", "in", todo.ids), ("state", "=", "done"), ("consume_line_ids", "!=", False)]
            )
            found = set()
            for line in produce_lines:
                consumed = line.consume_line_ids.lot_id.ids
                consumed_by_lot.setdefault(line.lot_id.id, set()).update(consumed)
                found.update(consumed)
            todo = self.browse(found - seen)
            seen |= found
        result = {}
        for lot in self:
            sources = {lot.id}
            stack = [lot.id]
            while stack:
                for lot_id in consumed_by_lot.get(stack.pop(), ()):
                    if lot_id not in sources:
                        sources.add(lot_id)
                        stack.append(lot_id)
            result[lot] = self.browse(sources) if lot.id else lot
        return result

    def _eudr_source_lots(self):
        """This lot and, recursively, every lot consumed to produce it."""
        self.ensure_one()
        return self._eudr_sources_by_lot()[self]

    def _compute_eudr_all(self):
        sources_by_lot = self._eudr_sources_by_lot()
        for lot in self:
            sources = sources_by_lot[lot]
            lot.eudr_all_statement_ids = sources.eudr_statement_ids
            lot.eudr_all_production_place_ids = sources.eudr_production_place_ids
