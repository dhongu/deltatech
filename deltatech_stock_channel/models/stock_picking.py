# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.sql import column_exists, create_column


class StockPicking(models.Model):
    _inherit = "stock.picking"

    stock_channel_id = fields.Many2one(
        "stock.channel",
        string="Stock Channel",
        compute="_compute_stock_channel_id",
        store=True,
        index="btree_not_null",
    )

    def _auto_init(self):
        # The existing transfers have no channel: skip the computation for all of them.
        if not column_exists(self.env.cr, "stock_picking", "stock_channel_id"):
            create_column(self.env.cr, "stock_picking", "stock_channel_id", "int4")
        return super()._auto_init()

    @api.depends("move_ids.stock_channel_id")
    def _compute_stock_channel_id(self):
        for picking in self:
            channels = picking.move_ids.stock_channel_id
            picking.stock_channel_id = channels if len(channels) == 1 else False

    def _get_reservation_locked(self):
        """Transfers with a reservation that only a reservation administrator can cancel."""
        return self.filtered(
            lambda p: p.state not in ("draft", "done", "cancel")
            and (
                p.company_id.stock_reservation_lock == "all"
                or (p.company_id.stock_reservation_lock == "channel" and p.move_ids.stock_channel_id)
            )
            and any(move.quantity and not move._should_bypass_reservation() for move in p.move_ids)
        )

    def _check_reservation_lock(self):
        locked = self._get_reservation_locked()
        if not locked:
            return
        if not self.env.su and not self.env.user.has_group("deltatech_stock_channel.group_reservation_manager"):
            raise UserError(
                self.env._(
                    "The reservation is locked: %s. Ask a reservation administrator to cancel it.",
                    ", ".join(locked.mapped("name")),
                )
            )
        for picking in locked:
            picking.message_post(body=self.env._("Reservation cancelled by %s", self.env.user.name))

    def _create_backorder(self, backorder_moves=None, from_manual_backorder=False):
        # The manual split unreserves the transfer: a locked reservation is kept, without stopping the split.
        pickings = self.with_context(keep_locked_reservation=True) if from_manual_backorder else self
        backorders = super(StockPicking, pickings)._create_backorder(backorder_moves, from_manual_backorder)
        return backorders.with_env(self.env)

    def do_unreserve(self):
        if self.env.context.get("keep_locked_reservation"):
            return super(StockPicking, self - self._get_reservation_locked()).do_unreserve()
        self._check_reservation_lock()
        return super().do_unreserve()
