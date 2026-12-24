# ©  2008-2022 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from odoo import models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        for picking in self:
            picking_type = picking.picking_type_id
            # lot names are generated only when the operation type creates lots
            if picking_type.use_create_lots and picking_type.code in ["incoming", "dropship"]:
                for line in picking.move_line_ids:
                    # a line with a lot, or with a name already typed, must not consume a number
                    if line.product_id.tracking == "lot" and not line.lot_name and not line.lot_id:
                        sequence = line.product_id.lot_sequence_id
                        if sequence:
                            line.lot_name = sequence.sudo().next_by_id()
                        else:
                            line.lot_name = self.env["ir.sequence"].sudo().next_by_code("stock.lot.serial")

        return super().button_validate()
