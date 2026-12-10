# Copyright (C) 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.safe_eval import safe_eval


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    postponed = fields.Boolean(string="Postponed", help="New transfers of this type are created postponed.")


class StockPicking(models.Model):
    _inherit = "stock.picking"

    @api.model
    def _default_postponed(self):
        picking_type = self.env["stock.picking.type"].browse(self.env.context.get("default_picking_type_id"))
        return picking_type.postponed

    postponed = fields.Boolean(
        string="Postponed",
        tracking=True,
        default=lambda self: self._default_postponed(),
        help="A postponed transfer stays in Waiting Another Operation and cannot be validated until it is released.",
    )

    @api.depends("postponed")
    def _compute_state(self):
        res = super()._compute_state()
        for picking in self.filtered(lambda p: p.state == "assigned" and p.postponed):
            picking.state = "waiting"
        return res

    def button_validate(self):
        for picking in self:
            if picking.postponed:
                raise UserError(self.env._("The transfer %s is postponed", picking.name))
        return super().button_validate()

    def _create_backorder(self, backorder_moves=None):
        backorders = super()._create_backorder(backorder_moves=backorder_moves)
        get_param = self.env["ir.config_parameter"].sudo().get_param
        if safe_eval(get_param("backorders.postponed", default="False")):
            backorders.write({"postponed": True})
        return backorders
