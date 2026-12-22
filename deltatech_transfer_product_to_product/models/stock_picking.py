from odoo import fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    # stored link, not a context key: the replacement leg must follow the source leg also when the
    # source is validated later, outside the wizard (e.g. after the backorder dialog was discarded)
    transfer_target_picking_id = fields.Many2one(
        "stock.picking",
        string="Replacement Transfer",
        copy=False,
        readonly=True,
        index="btree_not_null",
        help="Transfer that brings in the replacement product. It is validated automatically, "
        "for the same quantity, when this transfer is validated.",
    )

    def _action_done(self):
        res = super()._action_done()
        for picking in self.filtered(lambda p: p.state == "done" and p.transfer_target_picking_id):
            target = picking.transfer_target_picking_id
            # a target validated in the same batch was already handled by super()
            if target not in self and target.state not in ("done", "cancel"):
                picking._complete_replacement_target(target)
        return res

    def action_cancel(self):
        # cancelling the source leg must not leave the replacement product to be received alone
        targets = self.transfer_target_picking_id.filtered(lambda p: p.state not in ("done", "cancel")) - self
        res = super().action_cancel()
        if targets:
            targets.action_cancel()
        return res

    def _complete_replacement_target(self, target):
        """Validate the replacement leg for the quantity actually removed by the source leg.

        The source leg is validated first (with the native backorder confirmation, if any);
        the replacement mirrors its done quantity and its backorder decision.
        """
        self.ensure_one()
        # executed quantity, not demand: without a backorder the done move keeps its original demand
        done_qty = sum(
            move.product_uom._compute_quantity(move.quantity, move.product_id.uom_id)
            for move in self.move_ids.filtered(lambda m: m.state == "done")
        )
        if not done_qty:
            return
        target_move = target.move_ids.filtered(lambda m: m.state not in ("done", "cancel"))[:1]
        target_qty = target_move.product_id.uom_id._compute_quantity(done_qty, target_move.product_uom)
        target_move.quantity = min(target_qty, target_move.product_uom_qty)
        target_move.picked = True
        no_backorder = self.env.context.get("cancel_backorder")
        target.with_context(
            button_validate_picking_ids=target.ids,
            skip_backorder=True,
            picking_ids_not_to_backorder=target.ids if no_backorder else [],
        ).button_validate()
        # keep the pair linked on the remaining quantity, so the next partial validation works the same
        source_backorder = self.backorder_ids.filtered(lambda p: p.state not in ("done", "cancel"))[:1]
        target_backorder = target.backorder_ids.filtered(lambda p: p.state not in ("done", "cancel"))[:1]
        if source_backorder and target_backorder:
            source_backorder.transfer_target_picking_id = target_backorder
