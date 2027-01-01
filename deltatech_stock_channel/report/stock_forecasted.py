# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, models


class StockForecastedProductProduct(models.AbstractModel):
    _inherit = "stock.forecasted_product_product"

    @api.model
    def action_unreserve_linked_picks(self, move_id):
        move = self.env["stock.move"].browse(move_id)
        self.env["stock.move"].browse(move._rollup_move_origs()).picking_id._check_reservation_lock()
        return super().action_unreserve_linked_picks(move_id)
