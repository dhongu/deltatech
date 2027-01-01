# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    stock_channel_id = fields.Many2one(
        "stock.channel", string="Stock Channel", check_company=True, index="btree_not_null", readonly=True
    )

    def _update_reserved_quantity(self, need, location_id, lot_id=None, package_id=None, owner_id=None, strict=True):
        if strict or self.product_id.uom_id.compare(need, 0) <= 0:
            # The shelf is already known, for example what the previous transfer has brought.
            return super()._update_reserved_quantity(need, location_id, lot_id, package_id, owner_id, strict)
        channel = self.stock_channel_id
        foreign = self.env["stock.channel"]._get_foreign_locations(channel, location_id)
        sources = location_id
        if channel.sudo().line_ids:
            sources = channel._get_source_locations(location_id)
        taken = 0.0
        # The locations already searched are excluded, because the channel can have a location and its parent.
        excluded = foreign.ids
        for source in sources:
            move = self.with_context(stock_channel_excluded_ids=tuple(excluded)) if excluded else self
            taken += super(StockMove, move)._update_reserved_quantity(
                need - taken, source, lot_id, package_id, owner_id, strict
            )
            if self.product_id.uom_id.compare(need, taken) <= 0:
                break
            excluded = [*excluded, source.id]
        return taken

    def _prepare_procurement_values(self):
        values = super()._prepare_procurement_values()
        if self.stock_channel_id:
            values["stock_channel_id"] = self.stock_channel_id.id
        return values

    @api.model
    def _prepare_merge_moves_distinct_fields(self):
        return [*super()._prepare_merge_moves_distinct_fields(), "stock_channel_id"]
