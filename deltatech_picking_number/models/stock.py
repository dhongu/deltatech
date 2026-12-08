# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    request_number = fields.Char(string="Request Number", copy=False)
    has_request_sequence = fields.Boolean(string="Has Request Sequence", compute="_compute_has_request_sequence")

    @api.depends("picking_type_id.request_sequence_id")
    def _compute_has_request_sequence(self):
        for picking in self:
            picking.has_request_sequence = bool(picking.picking_type_id.request_sequence_id)

    def action_get_number(self):
        for picking in self:
            if not picking.request_number and picking.picking_type_id.request_sequence_id:
                request_number = picking.picking_type_id.request_sequence_id.next_by_id()
                if request_number:
                    picking.write({"request_number": request_number, "name": request_number})

    def unlink(self):
        for picking in self:
            if picking.request_number:
                raise UserError(self.env._("The document %s has been numbered", picking.request_number))
        return super().unlink()


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    request_sequence_id = fields.Many2one("ir.sequence", string="Sequence on Request")
