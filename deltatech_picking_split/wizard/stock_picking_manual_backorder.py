# ©  2015-2022 Deltatech
# See README.rst file on addons root folder for license details


from odoo import api, fields, models
from odoo.exceptions import UserError


class ManualBackOrder(models.TransientModel):
    _name = "stock.picking.manual.backorder"
    _description = "ManualBackOrder"

    line_ids = fields.One2many("stock.picking.manual.backorder.line", "manual_backorder_id")

    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        active_id = self.env.context.get("active_id")
        picking = self.env["stock.picking"].browse(active_id)
        if picking.state in ["done", "cancel"]:
            raise UserError(self.env._("The transfer status does not allow the change"))

        line_ids = []
        for move in picking.move_ids:
            # forecast_availability is in the product unit and is negative when stock is missing;
            # the kept quantity is in the move unit, between 0 and the demand
            forecast = move.product_id.uom_id._compute_quantity(
                move.forecast_availability, move.uom_id, rounding_method="HALF-UP"
            )
            kept_qty = min(max(forecast, move.quantity, 0.0), move.product_uom_qty)
            values = {
                "product_id": move.product_id.id,
                "move_id": move.id,
                "product_uom_qty": move.product_uom_qty,
                "kept_qty": kept_qty,
            }
            line_ids += [(0, 0, values)]
        defaults["line_ids"] = line_ids
        return defaults

    def _check_kept_quantities(self, picking):
        # the onchange only guards the form; RPC/imports reach this method directly and the
        # wizard may be stale, so the bounds are checked against the current move demand
        if picking.state in ["done", "cancel"]:
            raise UserError(self.env._("The transfer status does not allow the change"))
        for line in self.line_ids:
            move = line.move_id
            if move.picking_id != picking:
                raise UserError(
                    self.env._("The move of %s does not belong to this transfer.", line.product_id.display_name)
                )
            if move.uom_id.compare(line.kept_qty, 0.0) < 0 or (
                move.uom_id.compare(line.kept_qty, move.product_uom_qty) > 0
            ):
                raise UserError(
                    self.env._(
                        "The kept quantity of %(product)s must be between 0 and the demand %(demand)s.",
                        product=line.product_id.display_name,
                        demand=move.product_uom_qty,
                    )
                )
            # lowering the demand does not unreserve picked lines (native _do_unreserve skips
            # them): a kept part below the picked quantity would ship the surplus twice,
            # once with the original and once with the backorder
            kept_in_part = not move.uom_id.is_zero(line.kept_qty) and (
                move.uom_id.compare(line.kept_qty, move.product_uom_qty) < 0
            )
            if kept_in_part:
                picked_qty = sum(
                    ml.uom_id._compute_quantity(ml.quantity, move.uom_id, rounding_method="HALF-UP")
                    for ml in move.move_line_ids
                    if ml.picked
                )
                if move.uom_id.compare(picked_qty, line.kept_qty) > 0:
                    raise UserError(
                        self.env._(
                            "%(product)s already has %(picked)s picked, more than the kept quantity "
                            "%(kept)s. Reduce the picked quantity to at most the kept quantity, "
                            "then split the transfer.",
                            product=line.product_id.display_name,
                            picked=picked_qty,
                            kept=line.kept_qty,
                        )
                    )

    def do_create_backorder(self):
        active_id = self.env.context.get("active_id")
        picking = self.env["stock.picking"].browse(active_id)
        self._check_kept_quantities(picking)
        lines = self.line_ids
        if all(line.move_id.uom_id.is_zero(line.kept_qty) for line in lines):
            raise UserError(self.env._("Keep a quantity on at least one line."))
        to_split = lines.filtered(
            lambda line: line.move_id.uom_id.compare(line.kept_qty, line.move_id.product_uom_qty) < 0
        )
        if not to_split:
            raise UserError(self.env._("Nothing to move: every line keeps its whole demand."))

        backorder_picking = picking.copy(
            {
                "name": "/",
                "state": "draft",
                "move_ids": [],
                "move_line_ids": [],
                "backorder_id": picking.id,
            }
        )
        # the link is Markup, so the message keeps it clickable instead of escaping it
        picking.message_post(body=self.env._("The backorder %s has been created.", backorder_picking._get_html_link()))

        # moves kept in part whose reservation will be dropped by lowering their demand
        reserved = to_split.move_id.filtered(lambda m: not m.uom_id.is_zero(m.quantity))
        for line in to_split:
            move = line.move_id
            if move.uom_id.is_zero(line.kept_qty):
                move.write({"picking_id": backorder_picking.id})
                move.move_line_ids.write({"picking_id": backorder_picking.id})
            else:
                diff = move.product_uom_qty - line.kept_qty
                move.write({"product_uom_qty": line.kept_qty})
                move.copy(
                    {
                        "picking_id": backorder_picking.id,
                        "product_uom_qty": diff,
                        "move_line_ids": [],
                    }
                )
        # lowering the demand drops the reservation of the move: the kept quantity is
        # reserved again, only on the moves that were reserved before the split
        reserved.filtered(
            lambda m: m.picking_id == picking and m.state in ("confirmed", "partially_available")
        )._action_assign()
        return True


class ManualBackOrderLine(models.TransientModel):
    _name = "stock.picking.manual.backorder.line"
    _description = "ManualBackOrderLine"

    manual_backorder_id = fields.Many2one("stock.picking.manual.backorder")
    product_id = fields.Many2one("product.product", readonly=True)
    move_id = fields.Many2one("stock.move", readonly=True)
    product_uom_qty = fields.Float(string="Demand", readonly=True)
    kept_qty = fields.Float(string="Kept")

    @api.onchange("kept_qty")
    def onchange_kept_qty(self):
        if self.kept_qty > self.product_uom_qty or self.kept_qty < 0:
            self.kept_qty = self.product_uom_qty
